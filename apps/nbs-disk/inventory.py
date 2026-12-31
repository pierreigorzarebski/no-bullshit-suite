"""Logical storage accounting and byte-verified duplicate groups."""

import hashlib
import stat
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

BLOCK = 256 * 1024


@dataclass(frozen=True)
class Item:
    path: Path
    size: int
    count: int
    directory: bool = False


class Inventory:
    def __init__(self, root, files):
        self.root = root
        self.files = files
        self.direct = defaultdict(list)
        self.sizes = defaultdict(int)
        self.counts = defaultdict(int)
        for file in files:
            self.direct[file.path.parent].append(Item(file.path, file.size, 1))
            for parent in file.path.parents:
                self.sizes[parent] += file.size
                self.counts[parent] += 1
                if parent == root:
                    break
        for path, size in self.sizes.items():
            if path != root:
                self.direct[path.parent].append(
                    Item(path, size, self.counts[path], True)
                )

    def children(self, path):
        return sorted(
            self.direct[path], key=lambda item: (-item.size, item.path.name.casefold())
        )


def inventory(job, root):
    files = []
    identities = set()
    for file in job.files(root):
        job.progress(f"Reading sizes · {job.seen:,} files")
        identity = (file.device, file.inode)
        if file.inode and identity in identities:
            job.skipped += 1
            continue
        if file.inode:
            identities.add(identity)
        files.append(file)
    job.check()
    files.sort(key=lambda f: f.size, reverse=True)
    job.progress("Building storage map…")
    return Inventory(root, files)


def unchanged(file):
    info = file.path.stat(follow_symlinks=False)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_size != file.size
        or info.st_mtime_ns != file.changed
        or info.st_dev != file.device
        or info.st_ino != file.inode
        or getattr(info, "st_file_attributes", 0)
        & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE)
    ):
        raise OSError("File changed after the scan")


def digest(job, file):
    unchanged(file)
    value = hashlib.sha256()
    with file.path.open("rb") as stream:
        while chunk := stream.read(BLOCK):
            job.check()
            value.update(chunk)
    unchanged(file)
    return value.digest()


def equal(job, left, right):
    unchanged(left)
    unchanged(right)
    with left.path.open("rb") as a, right.path.open("rb") as b:
        while True:
            job.check()
            chunk = a.read(BLOCK)
            if chunk != b.read(BLOCK):
                return False
            if not chunk:
                break
    unchanged(left)
    unchanged(right)
    return True


def duplicates(job, files):
    """Only equal-sized candidates are hashed. A hash never establishes equality."""
    sizes = defaultdict(list)
    for file in files:
        job.check()
        if file.size:
            sizes[file.size].append(file)
    result = []
    for group in sizes.values():
        if len(group) < 2:
            continue
        hashed = defaultdict(list)
        for file in group:
            job.check()
            job.seen += 1
            job.progress(f"Checking content · {job.seen:,} candidates")
            try:
                hashed[digest(job, file)].append(file)
            except OSError:
                job.skipped += 1
        for candidates in hashed.values():
            if len(candidates) < 2:
                continue
            # Partition even an unexpected hash collision by comparing actual bytes.
            verified = []
            for item in candidates:
                try:
                    for partition in verified:
                        if equal(job, item, partition[0]):
                            partition.append(item)
                            break
                    else:
                        verified.append([item])
                except OSError:
                    job.skipped += 1
            result.extend(part for part in verified if len(part) > 1)
    return sorted(result, key=lambda g: g[0].size * (len(g) - 1), reverse=True)
