"""A flat folder of ordinary Markdown. Links are titles, never paths."""

import csv
import io
import os
import re
from pathlib import Path

from cards import Library
from kit import write_text

WIKI = re.compile(r"\[\[([^\[\]\n]+)\]\]")


def path_for(root, title):
    name = title.strip()
    if (
        not name
        or len(name) > 140
        or name.endswith(".")
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
    ):
        raise ValueError("Choose a short note name without path separators.")
    path = root / (name + ".md")
    if (
        os.path.isreserved(path.name)
        if hasattr(os.path, "isreserved")
        else path.is_reserved()
    ) or path.is_symlink():
        raise ValueError("Choose a different file name.")
    return path


def commit(path, body, original):
    if (
        path.is_symlink()
        or (path.read_text(encoding="utf-8-sig") if path.exists() else None) != original
    ):
        raise ValueError(
            "This file changed outside Notes. Save a copy to keep both versions."
        )
    if original is None:
        with path.open("x", encoding="utf-8") as file:
            file.write(body)
    else:
        write_text(path, body)


def links(body):
    return {link.strip().casefold() for link in WIKI.findall(body)}


def export_cards(path, deck, body):
    data = io.StringIO()
    writer = csv.writer(data)
    writer.writerow(["deck", "front", "back"])
    for line in body.splitlines():
        front, sep, back = line.partition(" :: ")
        if sep and front.strip() and back.strip():
            writer.writerow([deck, front.strip().lstrip("- "), back.strip()])
    data.seek(0)
    library = Library(Path(path))
    try:
        return library.load(data)
    finally:
        library.db.close()
