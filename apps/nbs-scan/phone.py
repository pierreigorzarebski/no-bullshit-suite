"""A short-lived, explicitly started one-photo receiver for a trusted LAN."""

import io
import ipaddress
import queue
import secrets
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

from pages import open_image

LIMIT = 20 * 1024 * 1024
FORM = b"""<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1">
<title>NBS Scan</title><style>body{background:#191b1d;color:white;font:18px system-ui;margin:2em}
button{background:#ffda32;color:#17191b;padding:1em;font:bold 1em system-ui;border:0}
input{display:block;margin:2em 0;max-width:100%}strong{color:#ffda32}</style>
<strong>NBS / SCAN</strong><h1>Send one photo</h1>
<p>Local network transfer over HTTP. Use a trusted network only.</p>
<input id="photo" type="file" accept="image/jpeg,image/png,image/webp" capture="environment">
<button id="send">Send to PC</button><p id="status"></p>
<script>
const send=document.getElementById('send'), info=document.getElementById('status');
send.onclick=async()=>{
 const file=document.getElementById('photo').files[0];
 if(!file){info.textContent='Choose a photo first.';return}
 send.disabled=true; info.textContent='Sending...';
 try { const r=await fetch(location.pathname,{method:'POST',body:file});
 info.textContent=r.ok?'Sent. You can close this tab.':'Try a smaller JPEG or PNG.';
 send.disabled=r.ok; }catch(e){info.textContent='Connection closed. Check the PC.';send.disabled=false;}
};
</script>"""


def interfaces():
    hosts = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    networks = [
        ipaddress.ip_network(cidr)
        for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ]
    return sorted(
        {
            h[4][0]
            for h in hosts
            if any(ipaddress.ip_address(h[4][0]) in net for net in networks)
        }
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Avoid logging URLs containing a one-use token.
        pass

    def setup(self):
        self.request.settimeout(15)
        super().setup()

    def allowed(self):
        return (
            secrets.compare_digest(self.path.encode(), self.server.token.encode())
            and time.monotonic() < self.server.expires
            and self.server.received.empty()
            and not self.server.done.is_set()
        )

    def reply(self, status, data=b""):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.allowed():
            self.reply(200, FORM)
        else:
            self.reply(404)

    def do_POST(self):
        if not self.allowed():
            self.reply(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= LIMIT:
                self.reply(413)
                return
            data = self.rfile.read(size)
            if len(data) != size:
                raise ValueError("Incomplete photo")
            photo = open_image(io.BytesIO(data))
        except (OSError, ValueError, Image.DecompressionBombError):
            self.reply(400)
            return
        with self.server.lock:
            if not self.allowed():
                self.reply(410)
                return
            self.server.received.put(photo)
            self.server.done.set()
        self.reply(200)


class Receiver(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, seconds=180):
        super().__init__((address, 0), Handler)
        self.token = "/" + secrets.token_urlsafe(24)
        self.url = f"http://{address}:{self.server_port}{self.token}"
        self.received = queue.Queue(maxsize=1)
        self.done = threading.Event()
        self.lock = threading.Lock()
        self.expires = time.monotonic() + seconds
        self.timeout = 0.25
        threading.Thread(target=self.listen_once, daemon=True).start()

    def listen_once(self):
        try:
            while not self.done.is_set() and time.monotonic() < self.expires:
                self.handle_request()
        finally:
            self.server_close()
            self.done.set()
