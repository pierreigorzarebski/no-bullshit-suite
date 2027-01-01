"""One offer, one decision and one verified file per paired connection."""

import hashlib
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

from pairing import receive, send

SERVICE = "nbs-transfer/1"
CHUNK = 256 * 1024


def valid_name(name):
    if (
        not isinstance(name, str)
        or not name.strip()
        or name.endswith((".", " "))
        or len(name.encode("utf-16-le")) > 510
        or re.search(r'[<>:"/\\|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]', name)
        or re.fullmatch(
            r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
            name.split(".")[0].rstrip(),
            re.IGNORECASE,
        )
    ):
        raise ValueError("This file name cannot be safely saved on Windows.")
    return name


def human(size):
    for unit in ("bytes", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{int(size):,} bytes" if unit == "bytes" else f"{size:,.2f} {unit}"
        size /= 1024
    return ""


def publish(path, folder, name):
    base = Path(name)
    for n in range(1, 10001):
        candidate = folder / (name if n == 1 else f"{base.stem} ({n}){base.suffix}")
        try:
            if os.name == "nt":
                path.rename(candidate)
            else:
                os.link(path, candidate)
            return candidate
        except FileExistsError:
            continue
    raise FileExistsError("Choose another destination.")


def progress(session, start, total, size):
    rate = total / max(0.05, time.monotonic() - start)
    session.emit("progress", (total, size, rate))


def offer(session, path):
    name = valid_name(path.name)
    if not path.is_file():
        raise ValueError("Select one regular file.")
    sock = session.sock
    with path.open("rb") as source:
        before = os.fstat(source.fileno())
        size = before.st_size
        send(sock, name=name, size=size)
        session.emit("status", "Waiting for file approval…")
        if receive(sock) != {"accept": True}:
            raise ConnectionError("The recipient declined the file.")
        sock.settimeout(35)
        session.emit("status", "Sending…")
        digest = hashlib.sha256()
        start = last = time.monotonic()
        total = 0
        while total < size:
            session.check()
            block = source.read(min(CHUNK, size - total))
            if not block:
                raise ValueError("The source changed during transfer.")
            sock.sendall(block)
            digest.update(block)
            total += len(block)
            if time.monotonic() - last > 0.15:
                progress(session, start, total, size)
                last = time.monotonic()
        after = os.fstat(source.fileno())
        if before.st_mtime_ns != after.st_mtime_ns or size != after.st_size:
            raise ValueError("The source changed during transfer.")
    session.check()
    progress(session, start, total, size)
    send(sock, sha256=digest.hexdigest())
    if receive(sock) != {"saved": True}:
        raise ConnectionError("The recipient did not confirm saving this file.")
    session.emit("complete", (path, digest.hexdigest()))


def accept(session, folder):
    sock = session.sock
    info = receive(sock)
    name = valid_name(info.get("name"))
    size = info.get("size")
    if type(size) is not int or not 0 <= size <= 2**63 - 1:
        raise ValueError("Invalid file length.")
    if not folder.is_dir() or shutil.disk_usage(folder).free < size:
        raise OSError("Choose a destination with enough free space.")
    approved = session.ask("offer", (name, size))
    send(sock, accept=approved)
    if not approved:
        raise InterruptedError("File declined.")
    sock.settimeout(35)
    session.emit("status", "Receiving…")
    with tempfile.TemporaryDirectory(dir=folder, prefix=".nbs-") as temp:
        path = Path(temp) / "incoming.part"
        digest = hashlib.sha256()
        total = 0
        start = last = time.monotonic()
        with path.open("xb") as target:
            while total < size:
                session.check()
                block = sock.recv(min(CHUNK, size - total))
                if not block:
                    raise ConnectionError("Transfer interrupted.")
                target.write(block)
                digest.update(block)
                total += len(block)
                if time.monotonic() - last > 0.15:
                    progress(session, start, total, size)
                    last = time.monotonic()
        progress(session, start, total, size)
        if receive(sock) != {"sha256": digest.hexdigest()}:
            raise ValueError("SHA-256 mismatch. No file was published.")
        session.check()
        if os.name == "nt":
            # Preserve Windows' downloaded-file checks on volumes supporting streams.
            try:
                Path(str(path) + ":Zone.Identifier").write_bytes(
                    b"[ZoneTransfer]\r\nZoneId=3\r\n"
                )
            except OSError:
                pass
        saved = publish(path, folder, name)
    session.emit("complete", (saved, digest.hexdigest()))
    try:
        send(sock, saved=True)
    except OSError:
        session.emit(
            "warning", f"Saved in {folder}. Could not confirm receipt with the sender."
        )
