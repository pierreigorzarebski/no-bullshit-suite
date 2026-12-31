"""Rectify a photographed sheet with a four-point projective transform."""

import math
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps


def solve(rows):
    """Solve an 8 × 8 augmented system with partial pivoting."""
    for k in range(len(rows)):
        pivot = max(range(k, len(rows)), key=lambda i: abs(rows[i][k]))
        rows[pivot], rows[k] = rows[k], rows[pivot]
        divisor = rows[k][k]
        if abs(divisor) < 1e-10:
            raise ValueError("Move the corners farther apart.")
        rows[k] = [value / divisor for value in rows[k]]
        for i, row in enumerate(rows):
            if i != k:
                rows[i] = [x - row[k] * y for x, y in zip(row, rows[k], strict=True)]
    return tuple(row[-1] for row in rows)


def transform(points):
    """Map output pixels back to the source, in clockwise screen order."""
    a, b, c, d = points
    for p, q, r in ((a, b, c), (b, c, d), (c, d, a), (d, a, b)):
        cross = (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])
        if cross <= 0:
            raise ValueError(
                "Keep the four corners in clockwise order without crossing."
            )
    w = round(max(math.dist(a, b), math.dist(c, d)))
    h = round(max(math.dist(a, d), math.dist(b, c)))
    if min(w, h) < 30 or w * h > 36_000_000:
        raise ValueError("Adjust the crop or use a smaller photo.")
    rows = []
    for (x, y), (u, v) in zip(((0, 0), (w, 0), (w, h), (0, h)), points, strict=True):
        # u = (a*x + b*y + c) / (g*x + h*y + 1), and similarly for v.
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    return (w, h), solve(rows)


def open_image(source):
    with Image.open(source, formats=["PNG", "JPEG", "BMP", "TIFF", "WEBP"]) as img:
        if img.width * img.height > 36_000_000 or min(img.size) < 30:
            raise ValueError(
                "Choose a photo between 30 pixels per side and 36 megapixels."
            )
        picture = ImageOps.exif_transpose(img).convert("RGB")
        picture.info.clear()
        return picture


@dataclass(eq=False)
class Sheet:
    name: str
    image: Image.Image
    mono: bool = False

    def __post_init__(self):
        self.reset()

    def reset(self):
        w, h = self.image.size
        self.points = [(0, 0), (w, 0), (w, h), (0, h)]

    def rotate(self):
        h = self.image.height
        self.image = self.image.transpose(Image.Transpose.ROTATE_270)
        new = [(h - y, x) for x, y in self.points]
        self.points = new[-1:] + new[:-1]

    def render(self):
        size, matrix = transform(self.points)
        result = self.image.transform(
            size, Image.Transform.PERSPECTIVE, matrix, resample=Image.Resampling.BICUBIC
        )
        if self.mono:
            return ImageOps.autocontrast(result.convert("L"), cutoff=1)
        return result


def export(pages, path):
    if not pages:
        raise ValueError("Add at least one photo.")
    if isinstance(path, (str, Path)):
        # A late invalid crop, encoder error or full disk cannot truncate
        # the user's previously saved PDF. Rename only a completed export.
        path = Path(path)
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            output = Path(temp) / "pages.pdf"
            with output.open("w+b") as stream:
                export(pages, stream)
            output.replace(path)
        return
    first, *others = pages
    front = first.render()
    front.save(
        path,
        "PDF",
        resolution=200,
        quality=92,
        save_all=True,
        append_images=[page.render() for page in others],
    )
