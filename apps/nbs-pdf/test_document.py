import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    DecodedStreamObject,
    DictionaryObject,
    NameObject,
)

from document import load, save, write


def fixture(path):
    # A real image XObject, searchable text, and an attachment.
    buf = io.BytesIO()
    Image.new("RGB", (300, 200), "#AB3456").save(buf, "PDF")
    writer = PdfWriter()
    page = writer.add_page(PdfReader(buf).pages[0])
    name = NameObject
    page["/Resources"][name("/Font")] = DictionaryObject(
        {
            name("/F1"): DictionaryObject(
                {
                    name("/Type"): name("/Font"),
                    name("/Subtype"): name("/Type1"),
                    name("/BaseFont"): name("/Helvetica"),
                }
            )
        }
    )
    content = DecodedStreamObject()
    content.set_data(
        page.get_contents().get_data() + b"\nBT /F1 14 Tf 50 100 Td (PRIVATE) Tj ET"
    )
    page.replace_contents(content)
    writer.add_attachment("original.txt", b"SECRET FILE")
    writer.add_metadata({"/Title": "PRIVATE TITLE"})
    writer.add_blank_page(350, 240)
    writer.write(str(path))


class DocumentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "source.pdf"
        fixture(self.path)
        self.pages = load(self.path)

    def output(self, pages, compress=True):
        stream = io.BytesIO()
        write(pages, stream, compress)
        return PdfReader(stream)

    def test_arrange_rotate_merge(self):
        first, second = self.pages
        second.rotate()
        other = load(self.path)
        pdf = self.output([second, first, other[0]])
        self.assertEqual(len(pdf.pages), 3)
        self.assertEqual(pdf.pages[0].rotation, 90)
        self.assertIn("PRIVATE", pdf.pages[1].extract_text())

    def test_redact_original_objects_are_gone(self):
        source = PdfReader(io.BytesIO(self.path.read_bytes()))
        self.assertTrue(source.attachments)
        self.assertIn("PRIVATE", source.pages[0].extract_text())
        original = source.pages[0].images[0].data
        self.pages[0].redact((0.52, 0.62), (0.1, 0.3))
        pdf = self.output(self.pages)
        self.assertFalse(pdf.attachments)
        self.assertFalse(pdf.metadata.title)
        self.assertFalse(pdf.pages[0].extract_text())
        self.assertNotIn(b"PRIVATE", pdf.stream.getvalue())
        self.assertNotIn(b"SECRET FILE", pdf.stream.getvalue())
        self.assertNotIn(original, pdf.stream.getvalue())
        self.assertEqual(len(pdf.pages[0].images), 1)
        self.assertLess(max(pdf.pages[0].images[0].image.getpixel((150, 200))), 8)
        self.assertGreater(pdf.pages[0].images[0].image.getpixel((20, 30))[0], 130)

    def test_mark_flattens_other_pages_too(self):
        self.pages[1].fill((0.15, 0.2), "test", 12)
        pdf = self.output(self.pages, False)
        self.assertFalse(pdf.pages[0].extract_text())
        self.assertLess(pdf.pages[1].images[0].image.convert("L").getextrema()[0], 70)
        with self.assertRaises(ValueError):
            self.pages[1].rotate()

    def test_split_and_refuse_overwrite(self):
        old = self.path.read_bytes()
        with self.assertRaises(FileExistsError):
            save(self.pages, self.path)
        self.assertEqual(self.path.read_bytes(), old)
        path = self.path.with_name("split.pdf")
        save(self.pages[:1], path)
        self.assertEqual(len(load(path)), 1)

    def test_empty(self):
        with self.assertRaises(ValueError):
            self.output([])
