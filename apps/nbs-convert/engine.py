"""Shared FFmpeg discovery, opt-in installation and safe file publication.

Kept identical in MPX Capture and Convert so either folder works by itself.
"""

import hashlib
import os
import shutil
import subprocess
import tempfile
import threading
import zipfile
from pathlib import Path
from tkinter import messagebox
from urllib.request import urlopen

from desktop import BASE

WHEEL_URL = "https://files.pythonhosted.org/packages/d9/07/73b19acba7237928a8199c5526d9370b842bf51db457c4cbe835d7d2b9cd/imageio_ffmpeg-0.8.2-py3-none-win_amd64.whl"
WHEEL_SHA = "c5d528e1daa9c17c71d7a600c31e1a0983ca739a20dd014159b2b7431b0b1ea7"
BINARY_SHA = "3256173f3f8bffd7df12227c68adf68025edb1832273a9530688a7bb1ed8edec"
MEMBER = "imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe"
CACHE = BASE / "engines" / "ffmpeg-9.0.2" / "ffmpeg.exe"
HIDDEN = subprocess.CREATE_NO_WINDOW


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def locate():
    override = os.environ.get("NBS_FFMPEG")
    if override:
        path = Path(override)
        if path.is_absolute() and path.is_file() and path.suffix.lower() == ".exe":
            return path
        raise OSError("NBS_FFMPEG must point to an existing absolute FFmpeg EXE path.")
    if CACHE.is_file() and not CACHE.is_symlink() and digest(CACHE) == BINARY_SHA:
        return CACHE
    # Deliberately skip implicit current-directory search on Windows.
    for directory in os.get_exec_path():
        path = Path(directory.strip('"')) / "ffmpeg.exe"
        if path.is_absolute() and path.is_file():
            return path
    return None


def download(target=CACHE):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        archive = Path(temp) / "engine.whl"
        with urlopen(WHEEL_URL, timeout=40) as response, archive.open("xb") as file:
            if not response.geturl().startswith("https://"):
                raise OSError("Insecure engine redirect.")
            while chunk := response.read(262144):
                if file.tell() + len(chunk) > 48 * 1024 * 1024:
                    raise OSError("Unexpected engine download size.")
                file.write(chunk)
        if digest(archive) != WHEEL_SHA:
            raise OSError("The FFmpeg download did not match its SHA-256 pin.")
        staged = Path(temp) / "engine.exe"
        with (
            zipfile.ZipFile(archive) as wheel,
            wheel.open(MEMBER) as source,
            staged.open("xb") as out,
        ):
            shutil.copyfileobj(source, out)
        if digest(staged) != BINARY_SHA:
            raise OSError("Unexpected FFmpeg executable.")
        staged.replace(target)
    return target


def with_engine(root, ready):
    """Call ready on the Tk thread. An absent engine never triggers a silent download."""
    try:
        path = locate()
    except OSError as exc:
        messagebox.showerror("FFmpeg", str(exc), parent=root)
        return
    if path:
        ready(path)
        return
    if not messagebox.askokcancel(
        "Optional media engine",
        "Download FFmpeg 9.0.2 from the imageio-ffmpeg wheel on PyPI (39 MB)?\n\nMPX Capture and Convert share this copy. No administrator rights are needed. To use your own version instead, put ffmpeg.exe on PATH.",
        parent=root,
    ):
        return
    root.status.set("Downloading and verifying FFmpeg…")
    root.busy(True)

    def finish(result):
        root.busy(False)
        if isinstance(result, Path):
            root.status.set("FFmpeg is ready.")
            ready(result)
        else:
            root.status.set(result)

    def worker():
        try:
            path = download()
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            root.after(0, finish, str(exc))
        else:
            root.after(0, finish, path)

    threading.Thread(target=worker, daemon=True).start()


def publish(staged, directory, stem, extension):
    """Use Windows' no-replace rename on the output volume, including races."""
    if not staged.is_file() or staged.stat().st_size == 0:
        raise ValueError("The encoder produced no data.")
    for number in range(1, 10001):
        suffix = "" if number == 1 else f" ({number})"
        candidate = directory / (stem + suffix + extension)
        try:
            if os.name == "nt":
                staged.rename(candidate)
            else:
                os.link(staged, candidate)
            return candidate
        except FileExistsError:
            continue
    raise FileExistsError("Choose a different output name.")


def clock(seconds):
    total = max(0, int(seconds))
    minutes, seconds = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02}:{seconds:02}"
