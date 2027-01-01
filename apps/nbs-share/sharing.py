"""A short-lived list of downloads. Never turn request input into a file path."""

import html
import os
import secrets
import socket
import stat
import sys
import threading
import time
from contextlib import suppress
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from urllib.parse import quote

from lan import local_ip

SKIP = (
    stat.FILE_ATTRIBUTE_REPARSE_POINT
    | stat.FILE_ATTRIBUTE_HIDDEN
    | stat.FILE_ATTRIBUTE_SYSTEM
)


def visible(info):
    return not getattr(info, "st_file_attributes", 0) & SKIP


@dataclass(frozen=True)
class Download:
    path: Path
    info: os.stat_result

    def matches(self, info):
        return (
            stat.S_ISREG(info.st_mode)
            and os.path.samestat(self.info, info)
            and self.info.st_size == info.st_size
            and self.info.st_mtime_ns == info.st_mtime_ns
        )

    def open(self):
        # Check both the directory entry and the opened handle. A replaced file
        # must not silently inherit a URL issued for the old one.
        info = self.path.lstat()
        if (
            not visible(info)
            or not self.matches(info)
            or self.path.resolve(strict=True) != self.path
        ):
            raise FileNotFoundError
        source = self.path.open("rb")
        try:
            if not self.matches(os.fstat(source.fileno())):
                raise FileNotFoundError
        except OSError:
            source.close()
            raise
        return source


def inventory(folder):
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or not visible(info):
        raise ValueError("Choose a visible folder, outside any shortcut or junction.")
    files = []
    for path in folder.resolve(strict=True).iterdir():
        if path.name.startswith("."):
            continue
        info = path.lstat()
        if visible(info) and stat.S_ISREG(info.st_mode):
            files.append(Download(path, info))
        if len(files) > 1000:
            raise ValueError("Choose a smaller folder with at most 1,000 files.")
    if not files:
        raise ValueError("No visible files in this folder.")
    return tuple(sorted(files, key=lambda file: file.path.name.casefold()))


def listing(files):
    rows = "".join(
        f'<a href="d{i}"><bdi>{html.escape(file.path.name)}</bdi><small>{file.info.st_size:,} bytes</small></a>'
        for i, file in enumerate(files)
    )
    return (
        """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NBS Share</title><style>
body{margin:3rem auto;padding:0 6%;max-width:38rem;background:#f5f5f2;color:#18191b;font:16px system-ui}
strong{background:#ffdf36;color:#111;padding:6px 10px;font-weight:900}h1{margin-top:2rem}
a{display:flex;gap:12px;justify-content:space-between;align-items:center;color:inherit;text-decoration:none;background:white;padding:18px;border-bottom:1px solid #ddd}
a:hover,a:focus{background:#ffed93}bdi{overflow-wrap:anywhere;font-weight:600}small{white-space:nowrap;color:#515356}
</style><strong>NBS</strong> &nbsp; Share<h1>Shared files</h1>
<p>Choose a file to download while the link is active.</p>"""
        + rows
    ).encode()


class Handler(BaseHTTPRequestHandler):
    server_version = "Share"
    sys_version = ""

    def log_message(self, *args):
        pass  # The request contains a private link.

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.server.live():
            self.send_error(410)
            return
        if self.path == self.server.prefix:
            self.headers_for("text/html; charset=utf-8", len(self.server.page))
            if self.command == "GET":
                self.wfile.write(self.server.page)
            return
        file = self.server.routes.get(self.path)
        if file is None:
            self.send_error(404)
            return
        try:
            source = file.open()
        except OSError:
            self.send_error(410)
            return
        with source:
            size = file.info.st_size
            self.headers_for("application/octet-stream", size, file.path.name)
            if self.command == "HEAD":
                return
            while size and self.server.live():
                block = source.read(min(size, 128 * 1024))
                if not block or not self.server.live():
                    return
                self.wfile.write(block)
                size -= len(block)

    def headers_for(self, mime, size, name=None):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
        )
        if name:
            self.send_header(
                "Content-Disposition",
                "attachment; filename*=UTF-8''" + quote(name, safe=""),
            )
        self.end_headers()


class Link(ThreadingHTTPServer):
    """Bounded HTTP server for a trusted private network, never a public endpoint."""

    allow_reuse_address = False

    def server_bind(self):
        # The URL uses a literal address. Avoid reverse DNS on the UI thread.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address

    def __init__(self, host, files, seconds):
        self.prefix = "/" + secrets.token_urlsafe(24) + "/"
        self.page = listing(files)
        self.routes = {f"{self.prefix}d{i}": file for i, file in enumerate(files)}
        self.lock = threading.Lock()
        self.active = set()
        self.revoked = threading.Event()
        self.deadline = time.monotonic() + seconds
        super().__init__((local_ip(host), 0), Handler)
        self.url = f"http://{host}:{self.server_port}{self.prefix}"
        self.timeout = 0.15
        self.thread = threading.Thread(target=self.listen_until_expiry, daemon=True)
        self.thread.start()

    def live(self):
        return not self.revoked.is_set() and time.monotonic() < self.deadline

    def verify_request(self, request, client_address):
        try:
            local_ip(client_address[0])
        except ValueError:
            return False
        with self.lock:
            if not self.live() or len(self.active) >= 8:
                return False
            request.settimeout(8)
            self.active.add(request)
            return True

    def shutdown_request(self, request):
        with self.lock:
            self.active.discard(request)
        super().shutdown_request(request)

    def listen_until_expiry(self):
        try:
            while self.live():
                self.handle_request()
        finally:
            self.stop()
            self.server_close()

    def stop(self):
        self.revoked.set()
        with self.lock:
            for request in self.active:
                with suppress(OSError):
                    request.shutdown(socket.SHUT_RDWR)

    def handle_error(self, request, client_address):
        # A browser can cancel a download, or Stop can close a socket mid-write.
        if not isinstance(sys.exception(), OSError):
            super().handle_error(request, client_address)
