import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from books import Book


class Reading(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_epub(self):
        path = self.root / "a.epub"
        with ZipFile(path, "w") as file:
            file.writestr(
                "META-INF/container.xml",
                '<a><rootfile full-path="Book/content.opf"/></a>',
            )
            file.writestr(
                "Book/content.opf",
                '<p><manifest><item id="a" href="one.html"/></manifest><spine><itemref idref="a"/></spine></p>',
            )
            file.writestr("Book/one.html", "<script>ignored</script><p>A &amp; B</p>")
        book = Book(path)
        self.addCleanup(book.close)
        self.assertEqual(book.prose(0), "A & B")

    def test_comic(self):
        path = self.root / "a.cbz"
        data = io.BytesIO()
        Image.new("RGB", (500, 250)).save(data, "PNG")
        with ZipFile(path, "w") as file:
            for n in (10, 2):
                file.writestr(f"{n}.png", data.getvalue())
        book = Book(path)
        self.addCleanup(book.close)
        self.assertEqual(book.titles, ["2", "10"])
        self.assertEqual(book.image(0, 100).size, (100, 50))
