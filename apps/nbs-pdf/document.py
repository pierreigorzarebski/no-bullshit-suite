"""Plan edits against immutable inputs. Rebuild marked documents from pixels."""

import io
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import pypdfium2 as pdfium
from PIL import ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter

from raster import render


@dataclass(eq=False)
class Page:
    source: Path
    data: bytes = field(repr=False)
    index: int
    rotation: int = 0
    # Positions are relative to the rotated preview, from its top left.
    marks: list = field(default_factory=list)

    def rotate(self):
        if self.marks:
            raise ValueError("Undo the page marks before rotating this page.")
        self.rotation = (self.rotation + 90) % 360

    def redact(self, start, end):
        (x, y), (u, v) = start, end
        if not (0 <= min(x, u) < max(x, u) <= 1 and 0 <= min(y, v) < max(y, v) <= 1):
            raise ValueError("Draw a box inside the page.")
        self.marks.append(("cover", (min(x, u), min(y, v), max(x, u), max(y, v))))

    def fill(self, point, text, size):
        self.marks.append(("text", (point, text, size)))

    def paint(self, scale=2):
        with pdfium.PdfDocument(self.data) as doc:
            doc.init_forms()
            image = render(doc, self.index, scale, self.rotation)
        draw = ImageDraw.Draw(image)
        w, h = image.size
        for kind, values in self.marks:
            if kind == "text":
                (x, y), text, size = values
                font = ImageFont.truetype("arial.ttf", round(scale * size))
                draw.text((x * w, y * h), text, fill="black", font=font, anchor="lt")
        # Always apply masks last. Later edits must not reveal covered pixels.
        for kind, values in self.marks:
            if kind == "cover":
                x, y, u, v = values
                draw.rectangle(
                    (int(x * w), int(y * h), int(u * w), int(v * h)), fill="black"
                )
        return image


def load(path):
    path = Path(path).resolve()
    data = path.read_bytes()
    with pdfium.PdfDocument(data) as document:
        return [Page(path, data, i) for i in range(len(document))]


def write(pages, output, compress=False):
    """A marked export never imports PDF objects from the input document."""
    if not pages:
        raise ValueError("Add at least one page.")
    writer = PdfWriter()
    readers = {}
    flattened = any(page.marks for page in pages)
    for page in pages:
        if flattened:
            image = page.paint()
            stream = io.BytesIO()
            image.save(
                stream,
                "PDF",
                resolution=144,
                quality=78 if compress else 96,
                subsampling=0,
            )
            stream.seek(0)
            writer.add_page(PdfReader(stream).pages[0])
        else:
            key = id(page.data)
            if key not in readers:
                readers[key] = PdfReader(io.BytesIO(page.data))
            new = writer.add_page(readers[key].pages[page.index])
            if page.rotation:
                new.rotate(page.rotation)
            if compress and new.get_contents() is not None:
                new.compress_content_streams()
    if compress:
        writer.compress_identical_objects()
    writer.write(output)


def save(pages, path, compress=False):
    """Fail if the destination already exists. Never replace the source."""
    path = Path(path)
    if path.exists():
        raise FileExistsError("Choose a new filename to keep the original safe.")
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        file = Path(temp) / "export.pdf"
        with file.open("wb") as stream:
            write(pages, stream, compress)
        # On Windows rename fails atomically if another writer got there first.
        if os.name == "nt":
            file.rename(path)
        else:
            os.link(file, path)
