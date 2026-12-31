"""Queue operations keep the playing item stable during edits."""

from dataclasses import dataclass, field
from pathlib import Path

AUDIO = {".mp3", ".wav", ".aac", ".m4a", ".flac", ".wma"}
VIDEO = {".mp4", ".m4v", ".mov", ".avi", ".wmv", ".mkv", ".webm"}


def clock(seconds):
    total = max(0, int(seconds))
    minutes, seconds = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02}:{seconds:02}"


@dataclass
class Playlist:
    paths: list[Path] = field(default_factory=list)
    current: int | None = None

    def add(self, files):
        skipped = 0
        for file in files:
            path = Path(file)
            if path.suffix.lower() not in AUDIO | VIDEO or not path.is_file():
                skipped += 1
                continue
            self.paths.append(path.resolve())
        return skipped

    def remove(self, index):
        self.paths.pop(index)
        if self.current == index:
            self.current = None
        elif self.current is not None and self.current > index:
            self.current -= 1

    def move(self, index, offset):
        target = index + offset
        if not 0 <= target < len(self.paths):
            return index
        self.paths[index], self.paths[target] = self.paths[target], self.paths[index]
        if self.current == index:
            self.current = target
        elif self.current == target:
            self.current = index
        return target

    def following(self, step=1, repeat=False):
        if not self.paths:
            return None
        if self.current is None:
            return 0
        target = self.current + step
        if repeat:
            return target % len(self.paths)
        if 0 <= target < len(self.paths):
            return target
        return None
