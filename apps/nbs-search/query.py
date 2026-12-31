"""Filename filters and incremental literal text search."""

import codecs
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from time import monotonic

CHUNK = 64 * 1024


@dataclass(frozen=True)
class Query:
    name: str = ""
    text: str = ""
    case: bool = False
    recursive: bool = True

    def matches(self, name):
        pattern = self.name
        if not self.case:
            name, pattern = name.casefold(), pattern.casefold()
        if any(c in pattern for c in "*?["):
            return fnmatchcase(name, pattern)
        return pattern in name


def first_line(job, path: Path, query: Query):
    """Return the first line number, even when a hit straddles a read boundary."""
    needle = query.text if query.case else query.text.casefold()
    if not needle:
        return 0
    with path.open("rb") as stream:
        sample = stream.read(4096)
        if sample.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            encoding = "utf-16"
        elif b"\x00" in sample:
            raise ValueError("Binary file")
        else:
            encoding = "utf-8-sig"
        stream.seek(0)
        decode = codecs.getincrementaldecoder(encoding)()
        tail = ""
        line = 1
        while True:
            job.check()
            block = stream.read(CHUNK)
            text = decode.decode(block, final=not block)
            window = tail + (text if query.case else text.casefold())
            index = window.find(needle)
            if index != -1:
                return line + window.count("\n", 0, index)
            if not block:
                return None
            # Keep just enough characters to complete a split match.
            consumed = max(0, len(window) - len(needle) + 1)
            line += window.count("\n", 0, consumed)
            tail = window[consumed:]


def search(job, root, query):
    matches = []
    flush = 0
    for file in job.files(root, query.recursive):
        if matches and monotonic() >= flush:
            job.send("rows", matches)
            matches = []
            flush = monotonic() + 0.1
        job.progress(f"{job.seen:,} files checked")
        if not query.matches(file.path.name):
            continue
        try:
            line = first_line(job, file.path, query)
        except (OSError, ValueError):
            job.skipped += 1
            continue
        if line is not None:
            matches.append((file, line))
            if len(matches) == 50:
                job.send("rows", matches)
                matches = []
    if matches:
        job.send("rows", matches)
    return f"{job.seen:,} files checked · {job.skipped:,} skipped"
