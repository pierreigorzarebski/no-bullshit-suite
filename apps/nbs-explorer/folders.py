"""Folder snapshots, sorting and independent navigation histories."""

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Entry:
    path: Path
    folder: bool
    size: int
    modified: float
    identity: tuple

    def check(self):
        stat = self.path.stat(follow_symlinks=False)
        if self.identity != (stat.st_dev, stat.st_ino):
            raise ValueError(
                f"{self.path.name} has been replaced. Refresh before continuing."
            )


def snapshot(path, stop):
    entries = []
    skipped = 0
    with os.scandir(path) as iterator:
        for item in iterator:
            if stop.is_set():
                break
            try:
                file = Path(item.path)
                info = file.stat(follow_symlinks=False)
                entries.append(
                    Entry(
                        file,
                        item.is_dir(),
                        info.st_size,
                        info.st_mtime,
                        (info.st_dev, info.st_ino),
                    )
                )
            except OSError:
                skipped += 1
    return entries, skipped


def visible(entries, query, key, descending):
    query = query.casefold()
    rows = [item for item in entries if query in item.path.name.casefold()]
    order = {
        "Name": lambda item: item.path.name.casefold(),
        "Size": lambda item: item.size,
        "Modified": lambda item: item.modified,
        "Type": lambda item: item.path.suffix.casefold(),
    }[key]
    rows.sort(key=order, reverse=descending)
    rows.sort(key=lambda item: not item.folder)
    return rows


@dataclass
class History:
    path: Path
    previous: list[Path] = field(default_factory=list)
    upcoming: list[Path] = field(default_factory=list)

    def visit(self, path, direction=0):
        """Commit a navigation only after the new folder opened successfully."""
        if path == self.path:
            return
        if direction < 0:
            self.upcoming.append(self.path)
            self.previous.pop()
        else:
            self.previous.append(self.path)
            if direction:
                self.upcoming.pop()
            else:
                self.upcoming.clear()
        self.path = path


def human_size(value):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB", "PiB"):
        if value < 1024 or unit == "PiB":
            return f"{value:,} B" if unit == "B" else f"{value:,.1f} {unit}"
        value /= 1024
