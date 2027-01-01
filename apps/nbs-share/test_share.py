import http.client
import tempfile
import unittest
from pathlib import Path

from sharing import Link, inventory
from symbols import decode, encode


class ShareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.file = self.folder / "café & tea.txt"
        self.file.write_bytes(b"hello")
        (self.folder / ".private").touch()
        (self.folder / "subfolder").mkdir()
        (self.folder / "subfolder" / "other.txt").touch()
        self.files = inventory(self.folder)

    def serve(self, seconds=15):
        self.link = Link("127.0.0.1", self.files, seconds)
        self.addCleanup(self.link.thread.join, 2)
        self.addCleanup(self.link.stop)
        self.prefix = self.link.prefix

    def request(self, path, method="GET"):
        connection = http.client.HTTPConnection(*self.link.server_address, timeout=2)
        try:
            connection.request(method, path)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def test_share_exact_list(self):
        self.serve()
        self.assertEqual(len(self.files), 1)
        self.assertEqual(decode(encode(self.link.url)), [self.link.url])
        page = self.request(self.prefix)[2].decode()
        self.assertIn("café &amp; tea.txt", page)
        self.assertNotIn(".private", page)
        code, headers, data = self.request(self.prefix + "d0")
        self.assertEqual((code, data), (200, b"hello"))
        self.assertIn("caf%C3%A9", headers["Content-Disposition"])
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(self.request(self.prefix + "d0", "HEAD")[2], b"")

    def test_no_uploads_or_arbitrary_paths(self):
        self.serve()
        for path in (
            "/",
            "/other/d0",
            self.prefix + "../d0",
            self.prefix + ".private",
            self.prefix + "d1",
        ):
            self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(self.request(self.prefix, "POST")[0], 501)

    def test_modified_or_replaced_files(self):
        self.serve()
        self.file.rename(self.folder / "old")
        self.file.write_bytes(b"other")
        self.assertEqual(self.request(self.prefix + "d0")[0], 410)
        self.file.unlink()
        self.assertEqual(self.request(self.prefix + "d0")[0], 410)

    def test_expiry(self):
        self.serve(0.1)
        self.link.thread.join(2)
        self.assertFalse(self.link.live())
        self.assertEqual(self.link.fileno(), -1)

    def test_stop(self):
        self.serve()
        self.link.stop()
        self.link.thread.join(2)
        self.assertFalse(self.link.live())
        self.assertEqual(self.link.fileno(), -1)
