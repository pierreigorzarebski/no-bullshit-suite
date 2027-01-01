"""One explicit LAN pairing per session, on top of mutual TLS 1.3.

The exchanged public certificates are untrusted until both people compare
the displayed fingerprint on their own screens. TLS proves possession of
the corresponding keys. Names and application data wait for both approvals.
"""

import hashlib
import json
import socket
import ssl
import struct
import tempfile
import threading
import time
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path
from queue import Queue

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from lan import endpoint, local_ip

TIMEOUT = 120


def identity(folder):
    """Persist a single local credential atomically, even on concurrent first use."""
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "identity.pem"
    if not file.exists():
        secret = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "NBS local device")])
        now = datetime.now(UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(secret.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=1))
            .not_valid_after(now + timedelta(days=3650))
            .add_extension(
                x509.BasicConstraints(ca=False, path_length=None), critical=True
            )
            .sign(secret, hashes.SHA256())
        )
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            path = Path(temp) / "device.pem"
            path.write_bytes(
                cert.public_bytes(serialization.Encoding.PEM)
                + secret.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                )
            )
            with suppress(FileExistsError):
                path.rename(file)
    cert = x509.load_pem_x509_certificate(file.read_bytes())
    return file, cert.public_bytes(serialization.Encoding.DER)


def read_exact(sock, size):
    data = bytearray()
    while len(data) < size:
        block = sock.recv(size - len(data))
        if not block:
            raise ConnectionError("The other device disconnected.")
        data.extend(block)
    return bytes(data)


def send_frame(sock, payload):
    sock.sendall(struct.pack("!I", len(payload)) + payload)


def frame(sock, limit):
    size = struct.unpack("!I", read_exact(sock, 4))[0]
    if not 0 < size <= limit:
        raise ValueError("Invalid packet size.")
    return read_exact(sock, size)


def send(sock, **fields):
    send_frame(
        sock,
        json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
    )


def receive(sock):
    try:
        data = json.loads(frame(sock, 65536).decode("utf-8"))
    except RecursionError as exc:
        raise ValueError("Invalid packet.") from exc
    if not isinstance(data, dict):
        raise ValueError("Expected an object.")  # noqa: TRY004 - invalid wire data
    return data


def close(sock):
    if sock is not None:
        with suppress(OSError):
            sock.shutdown(socket.SHUT_RDWR)
        sock.close()


def secure(sock, server, credential, service):
    file, local = credential
    send_frame(sock, local)
    remote = frame(sock, 4096)
    if local == remote:
        raise ValueError(
            "Both endpoints have the same identity. Choose another device."
        )
    context = ssl.SSLContext(
        ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT
    )
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    # No DNS on this path. Pin the exact peer leaf for this connection only.
    context.check_hostname = False
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_cert_chain(file)
    context.load_verify_locations(cadata=remote)
    context.set_alpn_protocols([service])
    channel = context.wrap_socket(sock, server_side=server)
    if (
        channel.selected_alpn_protocol() != service
        or channel.getpeercert(binary_form=True) != remote
    ):
        close(channel)
        raise ValueError("Choose the same NBS tool on both devices.")
    # Use the same order on both screens. This is a comparison value, not a password.
    fingerprints = sorted(hashlib.sha256(cert).digest() for cert in (local, remote))
    code = hashlib.sha256(b"".join(fingerprints)).hexdigest()[:16].upper()
    return (
        channel,
        hashlib.sha256(remote).hexdigest(),
        "  ".join(code[i : i + 4] for i in range(0, 16, 4)),
    )


class Session:
    """A network worker owns the socket. Tk only submits decisions and reads events."""

    def __init__(self, folder, service):
        self.folder = folder
        self.service = service
        self.events = Queue()
        self.stopped = threading.Event()
        self.decision = threading.Event()
        self.sock = None
        self.peer = None
        self.approved = False

    def emit(self, kind, value=None):
        self.events.put((kind, value))

    def stop(self):
        self.stopped.set()
        self.decision.set()
        close(self.sock)

    def check(self):
        if self.stopped.is_set():
            raise InterruptedError("Cancelled.")

    def decide(self, approved):
        self.approved = approved
        self.decision.set()

    def ask(self, kind, details):
        self.approved = False
        self.decision.clear()
        self.check()
        self.emit(kind, details)
        if not self.decision.wait(TIMEOUT):
            raise TimeoutError("Approval expired.")
        self.check()
        return self.approved

    def connect(self, host, address):
        if address:
            sock = socket.socket()
            self.sock = sock
            sock.settimeout(10)
            sock.connect(endpoint(address))
            return sock
        with socket.socket() as listener:
            self.sock = listener
            listener.bind((local_ip(host), 0))
            listener.listen(1)
            listener.settimeout(0.4)
            self.emit("listening", f"{host}:{listener.getsockname()[1]}")
            deadline = time.monotonic() + TIMEOUT
            while time.monotonic() < deadline:
                self.check()
                try:
                    sock, remote = listener.accept()
                except TimeoutError:
                    continue
                try:
                    local_ip(remote[0])
                except ValueError:
                    close(sock)
                    continue
                self.sock = sock
                return sock
        raise TimeoutError("Pairing invitation expired.")

    def start(self, work, *, host=None, address=None):
        if bool(host) == bool(address):
            raise ValueError("Choose exactly one of Listen or Connect.")
        self.worker = threading.Thread(
            target=self.run, args=(host, address, work), daemon=True
        )
        self.worker.start()

    def run(self, host, address, work):
        try:
            credential = identity(self.folder)
            self.check()
            raw = self.connect(host, address)
            self.check()
            raw.settimeout(10)
            remote = raw.getpeername()[0]
            self.sock, self.peer, code = secure(
                raw, not address, credential, self.service
            )
            self.sock.settimeout(TIMEOUT + 5)
            if not self.ask("confirm", (remote, code)):
                raise InterruptedError("Pairing declined.")
            send(self.sock, approved=True)
            if receive(self.sock) != {"approved": True}:
                raise ValueError("The other device did not approve.")
            self.check()
            work(self)
        except (OSError, ValueError, ssl.SSLError) as exc:
            self.emit("error", "Cancelled." if self.stopped.is_set() else str(exc))
        finally:
            close(self.sock)
            self.emit("closed")
