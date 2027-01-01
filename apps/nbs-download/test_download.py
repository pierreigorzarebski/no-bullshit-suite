import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from fetcher import staging, suggested, transfer
from kit import save


class TestDownloads(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        body = b"abcdefghij" * 1000
        self.content = body

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                offset = 0
                if self.headers.get("If-Range") == '"sample"':
                    offset = int(self.headers["Range"][6:-1])
                self.send_response(206 if offset else 200)
                if offset:
                    self.send_header(
                        "Content-Range", f"bytes {offset}-{len(body) - 1}/{len(body)}"
                    )
                self.send_header("ETag", '"sample"')
                self.send_header("Content-Length", str(len(body) - offset))
                self.end_headers()
                self.wfile.write(body[offset:])

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
        self.item = {
            "id": "f" * 32,
            "url": f"http://127.0.0.1:{server.server_port}/file",
            "path": str(Path(temp.name) / "result"),
        }
        self.dest, self.part, self.state = staging(self.item)

    def download(self):
        return transfer(self.item, threading.Event(), lambda: 0, lambda *_: None)

    def test_resume_and_preserve(self):
        self.part.write_bytes(self.content[:456])
        save(self.state, {"url": self.item["url"], "validator": '"sample"'})
        self.assertEqual(self.download(), "Complete")
        self.assertEqual(self.dest.read_bytes(), self.content)
        with self.assertRaises(FileExistsError):
            self.download()

    def test_changed_resource(self):
        self.part.write_bytes(b"old")
        save(self.state, {"url": self.item["url"], "validator": '"old"'})
        self.download()
        self.assertEqual(self.dest.read_bytes(), self.content)

    def test_links(self):
        self.assertEqual(suggested("https://example.org/a%20b.pdf"), "a b.pdf")
        for value in ("file:///x", "ftp://server", "https://name:password@server"):
            with self.assertRaises(ValueError):
                suggested(value)
