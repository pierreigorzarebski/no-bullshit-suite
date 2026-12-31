"""Monotonic clocks with explicit pause and completion transitions."""

import math
import re
from dataclasses import dataclass, field


def duration(raw: str) -> int:
    """Parse MM:SS or HH:MM:SS. Reject carry-over to catch typing mistakes."""
    if not re.fullmatch(r"(?:[0-9]{1,2}:)?[0-9]{1,2}:[0-5][0-9]", raw.strip()):
        raise ValueError("Use MM:SS or HH:MM:SS, for example 05:30.")
    *hours, minutes, seconds = map(int, raw.split(":"))
    if hours and minutes >= 60:
        raise ValueError("Minutes must be below 60 when hours are set.")
    total = sum(hours) * 3600 + minutes * 60 + seconds
    if not total:
        raise ValueError("Set a duration longer than zero.")
    return total


def display(seconds: float, precise=False) -> str:
    units = int(seconds * 100) if precise else math.ceil(seconds) * 100
    minutes, remainder = divmod(units, 6000)
    hours, minutes = divmod(minutes, 60)
    stamp = f"{hours:02}:{minutes:02}:{remainder // 100:02}"
    return stamp + (f".{remainder % 100:02}" if precise else "")


@dataclass
class Clock:
    limit: int | None = None
    started: float | None = None
    bank: float = 0
    laps: list[float] = field(default_factory=list)

    @property
    def running(self):
        return self.started is not None

    @property
    def finished(self):
        return self.limit is not None and self.bank >= self.limit

    def elapsed(self, now):
        value = self.bank + (now - self.started if self.running else 0)
        return min(self.limit, value) if self.limit else value

    def toggle(self, now):
        if self.running:
            self.bank = self.elapsed(now)
            self.started = None
        elif not self.finished:
            self.started = now

    def expire(self, now):
        if self.running and self.limit and self.elapsed(now) >= self.limit:
            self.toggle(now)
            return True
        return False

    def lap(self, now):
        if self.running and self.limit is None:
            self.laps.append(self.elapsed(now))


def focus_plan(work, rest, rounds):
    if not re.fullmatch(r"[1-9][0-9]?", rounds.strip()):
        raise ValueError("Use 1 to 99 rounds.")
    work, rest = duration(work), duration(rest)
    count = int(rounds)
    phases = []
    for index in range(1, count + 1):
        phases.append((f"Focus {index} of {count}", work))
        if index < count:
            phases.append((f"Break after round {index}", rest))
    return phases
