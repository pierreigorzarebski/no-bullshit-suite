"""Build a dry run first. Never replace a file to make room for a rename."""

import os
import re
from dataclasses import dataclass
from pathlib import Path


def validate(name):
    if (
        not name
        or name.endswith((".", " "))
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
    ):
        raise ValueError(f"Invalid Windows filename: {name!r}")
    if len(name.encode("utf-16-le")) > 510:
        raise ValueError("A proposed name is longer than 255 characters.")
    if re.fullmatch(
        r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
        name.partition(".")[0].strip(),
        re.IGNORECASE,
    ):
        raise ValueError(f"Reserved Windows filename: {name}")


@dataclass(frozen=True)
class Rule:
    find: str = ""
    replacement: str = ""
    prefix: str = ""
    suffix: str = ""
    number: bool = False

    def name(self, source, index):
        stem = source.stem
        if self.find:
            stem = stem.replace(self.find, self.replacement)
        number = f"{index:03d}_" if self.number else ""
        return f"{self.prefix}{number}{stem}{self.suffix}{source.suffix}"


def identity(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file: {path.name}")
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


@dataclass(frozen=True)
class Move:
    source: Path
    target: Path
    fingerprint: tuple

    def inverse(self):
        return Move(self.target, self.source, self.fingerprint)

    def check(self):
        if self.source.parent != self.target.parent:
            raise ValueError("Moving files between folders is unsupported.")
        if identity(self.source) != self.fingerprint:
            raise ValueError(f"File has changed: {self.source.name}")
        if os.path.lexists(self.target):
            raise FileExistsError(f"Destination already exists: {self.target.name}")


def plan(files, rule):
    changes = []
    destinations = set()
    for i, source in enumerate(files, 1):
        name = rule.name(source, i)
        validate(name)
        target = source.with_name(name)
        if name == source.name:
            continue
        if target in destinations:
            raise ValueError(f"Two files would be named {name}")
        destinations.add(target)
        move = Move(source, target, identity(source))
        move.check()
        changes.append(move)
    return changes


def execute(moves):
    """Return a checked inverse batch. A mid-batch failure triggers best-effort rollback."""
    if os.name != "nt":
        raise OSError("This tool relies on Windows no-overwrite rename semantics.")
    for move in moves:
        move.check()
    completed = []
    try:
        for move in moves:
            move.check()
            move.source.rename(move.target)
            completed.append(move.inverse())
    except (OSError, ValueError) as failure:
        incomplete = []
        for reverse in reversed(completed):
            try:
                reverse.check()
                reverse.source.rename(reverse.target)
            except (OSError, ValueError):
                incomplete.append(str(reverse.source))
        if incomplete:
            raise OSError(
                "Could not roll back these files:\n" + "\n".join(incomplete)
            ) from failure
        raise
    return list(reversed(completed))
