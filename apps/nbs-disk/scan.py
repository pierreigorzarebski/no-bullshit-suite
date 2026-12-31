"""Read-only, cancellable traversal. No Tk calls on worker threads."""

import logging
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from queue import Full, Queue
from threading import Event, Thread
from time import monotonic


def size_text(value):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if value < 1024 or unit == "PiB":
            return f"{value:,} B" if unit == "B" else f"{value:,.1f} {unit}"
        value /= 1024


class Cancelled(Exception):
    pass


@dataclass(frozen=True, slots=True)
class File:
    path: Path
    size: int
    changed: int
    device: int = 0
    inode: int = 0


class Scan:
    def __init__(self):
        self.stop = Event()
        self.events = Queue(maxsize=32)
        self.seen = 0
        self.skipped = 0
        self.last = 0

    def check(self):
        if self.stop.is_set():
            raise Cancelled

    def send(self, kind, value):
        # Backpressure bounds the queue if a fast drive outruns the UI.
        while True:
            self.check()
            try:
                self.events.put((kind, value), timeout=0.1)
                return
            except Full:
                continue

    def progress(self, status):
        if monotonic() - self.last > 0.15:
            self.last = monotonic()
            self.send("progress", status)

    def start(self, target, *args):
        def work():
            try:
                self.send("done", target(self, *args))
            except Cancelled:
                pass  # The UI detaches this queue on cancellation.
            except Exception as exc:
                # Keep the traceback in a developer console and notify the UI
                # even if the worker fails outside a filesystem operation.
                logging.getLogger(__name__).exception("Scan worker failed")
                if not self.stop.is_set():
                    try:
                        self.send("error", str(exc))
                    except Cancelled:
                        pass

        Thread(target=work, daemon=True).start()

    def files(self, root, recursive=True):
        if not root.is_dir():
            raise NotADirectoryError(f"Choose a readable folder: {root}")
        stack = [root]
        while stack:
            self.check()
            folder = stack.pop()
            try:
                with os.scandir(folder) as entries:
                    for item in entries:
                        self.check()
                        try:
                            info = item.stat(follow_symlinks=False)
                            # Junctions, symlinks and cloud placeholders can lead
                            # outside the user's tree or fetch remote content.
                            if getattr(info, "st_file_attributes", 0) & (
                                stat.FILE_ATTRIBUTE_REPARSE_POINT
                                | stat.FILE_ATTRIBUTE_OFFLINE
                            ) or stat.S_ISLNK(info.st_mode):
                                self.skipped += 1
                            elif stat.S_ISDIR(info.st_mode):
                                if recursive:
                                    stack.append(Path(item.path))
                            elif stat.S_ISREG(info.st_mode):
                                self.seen += 1
                                path = Path(item.path)
                                # Windows DirEntry.stat may omit the file ID needed for hard links.
                                actual = path.stat(follow_symlinks=False)
                                if stat.S_ISREG(actual.st_mode):
                                    yield File(
                                        path,
                                        actual.st_size,
                                        actual.st_mtime_ns,
                                        actual.st_dev,
                                        actual.st_ino,
                                    )
                        except OSError:
                            self.skipped += 1
            except OSError:
                if folder == root:
                    raise
                self.skipped += 1
