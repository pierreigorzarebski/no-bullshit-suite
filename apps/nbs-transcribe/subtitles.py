"""Subtitle files use integer milliseconds throughout, including after edits."""

import html
import re
import tempfile
from pathlib import Path

from engine import publish


def stamp(ms, separator="."):
    seconds, frac = divmod(ms, 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02}{separator}{frac:03}"


def milliseconds(text):
    match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)(?:[,.](\d{1,3}))?", text.strip())
    if not match:
        raise ValueError("Use hh:mm:ss.mmm for subtitle times.")
    h, m, s, frac = match.groups()
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(
        (frac or "").ljust(3, "0")
    )


def encode(cues, fmt):
    if not cues:
        raise ValueError("Transcribe a file first.")
    if fmt == "TXT":
        return " ".join(c.text for c in cues) + "\n"
    if fmt not in ("SRT", "VTT"):
        raise ValueError("Choose TXT, SRT or VTT.")
    separator = "," if fmt == "SRT" else "."
    parts = ["WEBVTT\n\n"] if fmt == "VTT" else []
    for i, cue in enumerate(cues, 1):
        if fmt == "SRT":
            parts.append(f"{i}\n")
        start, end = stamp(cue.start, separator), stamp(cue.end, separator)
        line = html.escape(cue.text, quote=False) if fmt == "VTT" else cue.text
        parts.append(f"{start} --> {end}\n{line}\n\n")
    return "".join(parts)


def save(cues, fmt, source, folder):
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        path = Path(temp) / "captions"
        path.write_text(encode(cues, fmt), encoding="utf-8", newline="\n")
        return publish(path, folder, source.stem, "." + fmt.lower())
