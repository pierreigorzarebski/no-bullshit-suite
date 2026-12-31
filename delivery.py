"""Versioned downloads shared by the Windows installer and Python launcher."""

import hashlib
import json
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
LIMIT = 256 * 1024 * 1024


@dataclass(frozen=True)
class App:
    owner: str
    slug: str
    name: str
    version: str
    summary: str
    exe: str
    pyz: str
    repository: str
    release: str

    def __post_init__(self):
        patterns = {
            "repository": r"[A-Za-z0-9][A-Za-z0-9._-]*",
            "release": r"\d+\.\d+\.\d+",
            "owner": r"[A-Za-z0-9][A-Za-z0-9-]*",
            "slug": r"nbs-[a-z0-9]+(?:-[a-z0-9]+)*",
            "version": r"\d+\.\d+\.\d+",
            "name": r"[A-Za-z0-9]+(?: [A-Za-z0-9]+)*",
            "exe": r"[0-9a-f]{64}",
            "pyz": r"[0-9a-f]{64}",
        }
        for field, pattern in patterns.items():
            if not re.fullmatch(pattern, getattr(self, field)):
                raise ValueError(f"Invalid catalog field {field}")

    def url(self, kind):
        if kind not in ("pyz", "exe"):
            raise ValueError("Unknown asset type")
        return (
            f"https://github.com/{self.owner}/{self.repository}/releases/"
            f"download/v{self.release}/{self.slug}.{kind}"
        )

    def source(self, base):
        return base / "source" / self.slug / self.version / f"{self.slug}.pyz"


def catalog(path=ROOT / "catalog.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    apps = [
        App(
            data["owner"], repository=data["repository"], release=data["release"], **app
        )
        for app in data["apps"]
    ]
    if not apps or any(
        len({getattr(a, field).lower() for a in apps}) != len(apps)
        for field in ("slug", "name")
    ):
        raise ValueError("The catalog must list distinct applications")
    return apps


def matches(path, expected):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > LIMIT:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def fetch(app, kind, target):
    """Check cached content first. Publish only verified files, even on retries."""
    url = app.url(kind)
    expected = getattr(app, kind)
    if matches(target, expected):
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": "NBS-Suite/0.3"})
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        partial = Path(temp) / "download"
        with urlopen(request, timeout=30) as response, partial.open("xb") as stream:
            if not response.geturl().startswith("https://"):
                raise ValueError("Refusing an insecure redirect")
            while chunk := response.read(1024 * 256):
                if stream.tell() + len(chunk) > LIMIT:
                    raise ValueError("Download exceeds the release size limit")
                stream.write(chunk)
        if not matches(partial, expected):
            raise ValueError(f"NBS {app.name} failed SHA-256 verification")
        partial.replace(target)
    return target


def launch_python(app, base):
    path = app.source(base)
    if not matches(path, app.pyz):
        raise ValueError(f"Restart the launcher to restore NBS {app.name}.")
    from runtime import choose

    interpreter = choose(app, base)
    if interpreter is None:
        return None
    windowed = interpreter.with_name("pythonw.exe")
    if windowed.is_file():
        interpreter = windowed
    return subprocess.Popen([str(interpreter), "-I", str(path)], cwd=path.parent)
