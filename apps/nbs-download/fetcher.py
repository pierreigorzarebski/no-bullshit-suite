"""HTTP downloads with validator-based resume and Windows no-replace publication."""

import os
import re
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from kit import read, save


def url(value):
    parts = urlsplit(value)
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or parts.username is not None
        or any(ord(c) < 33 for c in value)
    ):
        raise ValueError("Enter an HTTP or HTTPS link without embedded credentials.")
    return value


def reserved(path):
    if hasattr(os.path, "isreserved"):
        return os.path.isreserved(path)
    return Path(path).is_reserved()


def suggested(value):
    name = unquote(urlsplit(url(value)).path.split("/")[-1])
    clean = re.sub(r'[\x00-\x1f<>:"/\\|?*\u202a-\u202e\u2066-\u2069]', "_", name)[
        :160
    ].strip(" .")
    return clean if clean and not reserved(clean) else "download.bin"


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url(newurl)
        if req.type == "https" and urlsplit(newurl).scheme != "https":
            raise ValueError("Refusing to downgrade an HTTPS link.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def staging(item):
    path = Path(item["path"])
    if not re.fullmatch("[0-9a-f]{32}", item["id"]):
        raise ValueError("Invalid queue entry.")
    part = path.parent / (".nbs-" + item["id"] + ".part")
    return path, part, part.with_suffix(".resume")


def validator(response):
    strong = response.headers.get("ETag", "")
    return (
        strong if strong.startswith('"') else response.headers.get("Last-Modified", "")
    )


def transfer(item, pause, limit, progress):
    destination, part, state = staging(item)
    if destination.exists() or part.is_symlink() or state.is_symlink():
        raise FileExistsError("Destination exists or the staging path is a link.")
    headers = {"Accept-Encoding": "identity", "User-Agent": "NBS-Download/1"}
    metadata = read(state, {})
    offset = part.stat().st_size if part.is_file() else 0
    if offset and metadata.get("validator") and metadata.get("url") == item["url"]:
        headers.update({"Range": f"bytes={offset}-", "If-Range": metadata["validator"]})
    else:
        offset = 0
    request = Request(url(item["url"]), headers=headers)
    with build_opener(Redirect).open(request, timeout=12) as response:
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("The server returned a transformed file.")
        length = response.headers.get("Content-Length")
        total = int(length) if length else None
        tag = validator(response)
        if response.status == 206:
            match = re.fullmatch(
                r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
            )
            if (
                not offset
                or not match
                or int(match[1]) != offset
                or tag != metadata["validator"]
            ):
                raise ValueError(
                    "Invalid resume response. Remove this entry and retry."
                )
            total = int(match[3])
            if int(match[2]) != total - 1 or (length and offset + int(length) != total):
                raise ValueError("Server returned an incomplete range.")
        elif response.status == 200:
            offset = 0
        else:
            raise OSError("Unexpected HTTP response.")
        # Truncate *before* recording a new validator, never the other way round.
        with part.open("ab" if offset else "wb") as target:
            save(state, {"url": item["url"], "validator": tag})
            done = offset
            started = last = time.monotonic()
            while not pause.is_set():
                speed = limit()
                size = min(65536, max(1024, speed // 8)) if speed else 65536
                start = time.monotonic()
                block = response.read1(size)
                if not block:
                    break
                target.write(block)
                done += len(block)
                now = time.monotonic()
                if now - last >= 0.2:
                    progress(
                        done, total, int((done - offset) / max(0.01, now - started))
                    )
                    last = now
                if speed:
                    pause.wait(max(0, len(block) / speed - (time.monotonic() - start)))
    if pause.is_set():
        return "Paused"
    if total is not None and done != total:
        raise OSError("Download interrupted. Resume to retry.")
    if os.name == "nt":
        try:
            Path(str(part) + ":Zone.Identifier").write_bytes(
                b"[ZoneTransfer]\r\nZoneId=3\r\n"
            )
        except OSError:
            pass
    part.rename(destination)
    state.unlink(missing_ok=True)
    progress(done, done, 0)
    return "Complete"
