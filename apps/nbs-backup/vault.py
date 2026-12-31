"""Versioned file snapshots with deduplicated objects and staged restores."""

import hashlib
import json
import os
import re
import stat
import tempfile
from datetime import UTC, datetime
from pathlib import Path, PureWindowsPath
from uuid import uuid4

CHUNK = 1024 * 1024
DIGEST = re.compile(r"[0-9a-f]{64}")
SNAPSHOT = re.compile(r"\d{8}T\d{12}Z-[0-9a-f]{12}\.json")


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def plain_directory(path, create=False):
    if create:
        path.mkdir(exist_ok=True)
    if linked(path) or not path.is_dir():
        raise ValueError(f"Expected a regular directory: {path}")
    return path


def safe_relative(value):
    """Treat the snapshot index as untrusted, even on a familiar network share."""
    if not isinstance(value, str):
        raise ValueError("Invalid snapshot path.")  # noqa: TRY004 - malformed JSON
    parts = value.split("/")
    for part in parts:
        if (
            not part
            or part.endswith((".", " "))
            or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
            or re.fullmatch(
                r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:LPT|COM)[0-9¹²³]",
                part.split(".")[0].rstrip(),
                re.IGNORECASE,
            )
        ):
            raise ValueError(f"Unsafe snapshot path: {value!r}")
    return Path(*parts)


def stream(source, output=None):
    digest = hashlib.sha256()
    size = 0
    with source.open("rb") as file:
        while chunk := file.read(CHUNK):
            digest.update(chunk)
            size += len(chunk)
            if output is not None:
                output.write(chunk)
    return digest.hexdigest(), size


def disjoint(a, b):
    if a.is_relative_to(b) or b.is_relative_to(a):
        raise ValueError("Choose separate folders. Neither may be inside the other.")


def abort(error):
    # os.walk silently skips inaccessible directories unless given this callback.
    raise error


def record(source, objects, temp):
    before = source.stat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f"Unsupported file: {source}")
    with temp.open("xb") as out:
        digest, size = stream(source, out)
        out.flush()
        os.fsync(out.fileno())
    after = source.stat()
    if (
        size != before.st_size
        or before.st_mtime_ns != after.st_mtime_ns
        or before.st_ino != after.st_ino
    ):
        raise ValueError(f"File changed during backup: {source}")
    dest = objects / digest
    if dest.exists() or dest.is_symlink():
        if linked(dest) or not dest.is_file() or stream(dest) != (digest, size):
            raise ValueError(f"Stored object failed verification: {digest}")
        temp.unlink()
    else:
        temp.rename(dest)
    return {"sha256": digest, "bytes": size, "modified": before.st_mtime_ns}


def snapshot(source, destination, progress=lambda _: None):
    """Publish an index only after every object was stored successfully."""
    root = plain_directory(Path(source)).resolve()
    drive = plain_directory(Path(destination)).resolve()
    disjoint(root, drive)
    vault = plain_directory(drive / "NBS Backup", True)
    objects = plain_directory(vault / "objects", True)
    indices = plain_directory(vault / "snapshots", True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    name = f"{stamp}-{uuid4().hex[:12]}.json"
    manifest = {"format": 1, "source": str(root), "entries": []}
    with tempfile.TemporaryDirectory(dir=vault) as temp:
        for folder, dirs, files in os.walk(root, onerror=abort):
            for item in sorted(dirs) + sorted(files):
                path = Path(folder) / item
                if linked(path):
                    raise ValueError(
                        f"Cannot snapshot a link, junction or cloud placeholder: {path}"
                    )
                relative = path.relative_to(root).as_posix()
                safe_relative(relative)
                entry = {"path": relative}
                if item in dirs:
                    entry["type"] = "directory"
                else:
                    progress(relative)
                    entry.update(record(path, objects, Path(temp) / "copy"))
                    entry["type"] = "file"
                manifest["entries"].append(entry)
        index = Path(temp) / name
        index.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        index.rename(indices / name)
    return indices / name


def indices(destination):
    directory = Path(destination) / "NBS Backup" / "snapshots"
    if not directory.exists():
        return []
    plain_directory(directory.parent)
    plain_directory(directory)
    return sorted(
        (p for p in directory.iterdir() if SNAPSHOT.fullmatch(p.name)), reverse=True
    )


def read(index):
    index = Path(index)
    if not SNAPSHOT.fullmatch(index.name) or linked(index) or not index.is_file():
        raise ValueError("Invalid snapshot index.")
    plain_directory(index.parent)
    plain_directory(index.parent.parent)
    doc = json.loads(index.read_text(encoding="utf-8"))
    if (
        not isinstance(doc, dict)
        or doc.get("format") != 1
        or not isinstance(doc.get("entries"), list)
    ):
        raise ValueError("Unsupported backup format.")
    seen = set()
    for entry in doc["entries"]:
        if not isinstance(entry, dict):
            raise ValueError("Invalid snapshot entry.")  # noqa: TRY004 - malformed JSON
        relative = safe_relative(entry.get("path"))
        key = PureWindowsPath(relative)
        if key in seen:
            raise ValueError("Duplicate path in snapshot.")
        seen.add(key)
        if entry.get("type") == "directory":
            continue
        if (
            entry.get("type") != "file"
            or not DIGEST.fullmatch(str(entry.get("sha256")))
            or type(entry.get("bytes")) is not int
            or entry["bytes"] < 0
            or type(entry.get("modified")) is not int
        ):
            raise ValueError("Invalid file record.")
    return doc


def recover(index, destination=None, progress=lambda _: None):
    """Verify in place, or copy into a new directory and verify before publishing."""
    index = Path(index)
    doc = read(index)
    objects = plain_directory(index.parent.parent / "objects")

    def check(folder):
        count = 0
        for entry in doc["entries"]:
            relative = safe_relative(entry["path"])
            progress(str(relative))
            target = folder / relative if folder else None
            if entry["type"] == "directory":
                if target:
                    target.mkdir(parents=True, exist_ok=True)
                continue
            digest = entry["sha256"]
            source = objects / digest
            if linked(source) or not source.is_file():
                raise ValueError(f"Invalid object for {relative}")
            expected = (digest, entry["bytes"])
            if target:
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as out:
                    actual = stream(source, out)
                if stream(target) != expected:
                    raise ValueError(f"Restored copy failed verification: {relative}")
                timestamp = entry["modified"]
                os.utime(target, ns=(timestamp, timestamp))
            else:
                actual = stream(source)
            if actual != expected:
                raise ValueError(f"Stored data failed verification: {relative}")
            count += 1
        return count

    if destination is None:
        return check(None)
    target = Path(destination)
    if target.exists() or target.is_symlink():
        raise FileExistsError("Restore requires a new folder name.")
    parent = plain_directory(target.parent).resolve()
    disjoint(target.resolve(), index.parent.parent.resolve())
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        stage = Path(temp) / "restored"
        stage.mkdir()
        count = check(stage)
        stage.rename(target)
    return count
