"""Read the EPUB spine, comic pages or PDF pages without extracting a ZIP to disk."""

import hashlib
import io
import posixpath
import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree as ET

import pypdfium2 as pdfium
from PIL import Image, ImageOps

from raster import render


def key(name):
    return [
        part.zfill(24) if part.isdecimal() else part.casefold()
        for part in re.split(r"(\d+)", name)
    ]


def member(archive, name, limit=8_000_000):
    data = archive.getinfo(name)
    if data.file_size > limit or data.flag_bits & 1:
        raise ValueError("This book contains an oversized or locked entry.")
    return archive.read(data)


def xml(archive, name):
    text = member(archive, name).decode("utf-8-sig")
    if "<!ENTITY" in text.upper() or "<!DOCTYPE" in text.upper():
        raise ValueError("External definitions are not supported.")
    return ET.fromstring(text)


def chapters(archive):
    root = xml(archive, "META-INF/container.xml").find(".//{*}rootfile")
    if root is None:
        raise ValueError("EPUB package not found.")
    name = root.attrib["full-path"]
    package = xml(archive, name)
    directory = posixpath.dirname(name)
    files = {
        item.attrib["id"]: posixpath.normpath(
            posixpath.join(directory, unquote(item.attrib["href"].split("#")[0]))
        )
        for item in package.findall(".//{*}manifest/{*}item")
    }
    return [
        files[node.attrib["idref"]]
        for node in package.findall(".//{*}spine/{*}itemref")
    ]


class Prose(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style"):
            self.skip += 1
        if not self.skip:
            if tag in (
                "p",
                "div",
                "section",
                "h1",
                "h2",
                "h3",
                "h4",
                "blockquote",
                "br",
                "li",
                "tr",
            ):
                self.parts.append("\n")
            if tag == "li":
                self.parts.append("• ")
            if tag == "img":
                self.parts.append(dict(attrs).get("alt") or "[Image]")

    def handle_endtag(self, tag):
        if tag in ("head", "script", "style"):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(re.sub(r"\s+", " ", data))

    def text(self):
        return "\n\n".join(
            line.strip() for line in "".join(self.parts).splitlines() if line.strip()
        )


class Book:
    def __init__(self, path):
        self.path = Path(path)
        self.kind = self.path.suffix.lower()
        self.archive = self.pdf = None
        with self.path.open("rb") as file:
            self.token = hashlib.file_digest(file, "sha256").hexdigest()
        try:
            if self.kind == ".pdf":
                self.pdf = pdfium.PdfDocument(self.path)
                self.titles = [f"Page {n + 1}" for n in range(len(self.pdf))]
            elif self.kind in (".epub", ".cbz", ".zip"):
                self.archive = zipfile.ZipFile(self.path)
                if self.kind == ".epub":
                    self.files = chapters(self.archive)
                else:
                    self.files = sorted(
                        (
                            name
                            for name in self.archive.namelist()
                            if name.lower().endswith(
                                (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")
                            )
                            and not name.startswith("__MACOSX/")
                        ),
                        key=key,
                    )
                self.titles = [Path(s).stem for s in self.files]
            else:
                raise ValueError("Open an EPUB, PDF or CBZ file.")
            if not self.titles:
                raise ValueError("This book has no readable pages.")
        except Exception:
            self.close()
            raise

    def prose(self, index):
        parser = Prose()
        parser.feed(
            member(self.archive, self.files[index]).decode("utf-8-sig", "replace")
        )
        parser.close()
        return parser.text()

    def image(self, index, width):
        if self.pdf is not None:
            current = max(1, self.pdf.get_page_size(index)[0])
            return render(self.pdf, index, width / current)
        data = member(self.archive, self.files[index], 50_000_000)
        with Image.open(
            io.BytesIO(data), formats=("JPEG", "PNG", "GIF", "BMP", "WEBP")
        ) as img:
            if img.width * img.height > 45_000_000:
                raise ValueError("This page is too large.")
            frame = ImageOps.exif_transpose(img).convert("RGB")
            frame.thumbnail((width, 5000), Image.Resampling.LANCZOS)
            return frame

    def close(self):
        if self.archive is not None:
            self.archive.close()
        if self.pdf is not None:
            self.pdf.close()
