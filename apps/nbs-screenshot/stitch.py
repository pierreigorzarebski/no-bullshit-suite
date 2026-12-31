"""Find a vertical translation from the pixels that actually moved.

A sticky title bar belongs at the beginning, a fixed footer at the end.
Rather than cropping either by a magic height, join frames through a row
inside their moving overlap. Keep only the pieces needed for the final PNG.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass

from PIL import Image, ImageChops


class AlignmentError(ValueError):
    """There is no defensible seam between two views."""


def profile(frame):
    width, height = frame.size
    margin = min(16, width // 16)
    return (
        frame.crop((margin, 0, width - margin, height))
        .convert("L")
        .resize((min(192, width - 2 * margin), height), Image.Resampling.BOX)
    )


def similar(a, b):
    if a.size != b.size:
        return False
    # Ignore tiny transient paint differences, e.g. a blinking insertion caret.
    diff = ImageChops.difference(a, b)
    return sum(diff.histogram()[12:]) <= max(4, a.width * a.height // 10000)


def votes(a, b):
    """Rare scan lines vote for how far the viewport advanced."""
    width, height = a.size
    left, right = a.tobytes(), b.tobytes()
    counts = Counter()
    for x0, x1 in ((0, width), (0, width // 2), (width // 2, width)):
        rows = defaultdict(list)
        for y in range(height):
            key = left[y * width + x0 : y * width + x1]
            rows[key].append(y)
        for y in range(height):
            key = right[y * width + x0 : y * width + x1]
            hits = rows.get(key, ())
            if 0 < len(hits) <= 6:
                counts.update(old - y for old in hits if 0 < old - y <= height * 0.9)
    return counts


@dataclass(frozen=True)
class Join:
    advance: int
    seam: int  # y in the new frame
    confidence: float


def align(a, b):
    if a.size != b.size:
        raise AlignmentError("Window size changed.")
    width, height = a.size
    counts = votes(a, b)
    candidates = []
    # Static areas provide no evidence for a translation. Count pixels where
    # a proposed match explains an observed change at the same screen position.
    moving = ImageChops.difference(a, b).point(lambda v: 255 if v > 12 else 0)
    for shift, support in counts.most_common(12):
        if support < 4:
            continue
        overlap = height - shift
        region = (0, 0, width, overlap)
        prior = (0, shift, width, height)
        residual = ImageChops.difference(a.crop(prior), b.crop(region))
        agree = residual.point(lambda v: 255 if v <= 8 else 0)
        changed = ImageChops.lighter(moving.crop(region), moving.crop(prior))
        good = ImageChops.darker(changed, agree)
        # Exclude pinned rows from both the seam search and the score.
        row_weight = good.resize((1, overlap), Image.Resampling.BOX).tobytes()
        active = [i for i, n in enumerate(row_weight) if n >= 3]
        if len(active) < 4:
            continue
        top, bottom = active[0], active[-1] + 1
        band = (0, top, width, bottom)
        matched = good.crop(band).histogram()[255]
        total = changed.crop(band).histogram()[255]
        quality = matched / max(1, total)
        if matched < 30 or quality < 0.76:
            continue
        middle = (top + bottom) // 2
        # A nearby clean line avoids cutting through a repainting caret.
        error = residual.resize((1, overlap), Image.Resampling.BOX).tobytes()
        radius = max(1, (bottom - top) // 5)
        seam = min(
            range(max(top, middle - radius), min(bottom, middle + radius + 1)),
            key=lambda i: (error[i], abs(middle - i)),
        )
        candidates.append((support * quality, Join(shift, seam, quality)))
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    if not candidates or (
        len(candidates) > 1 and candidates[1][0] >= 0.94 * candidates[0][0]
    ):
        raise AlignmentError(
            "No unique overlap. Try a tighter region or smaller scroll steps."
        )
    return candidates[0][1]


class Panorama:
    def __init__(self, frame, max_pixels=100_000_000):
        self.parts = []
        self.last = frame
        self.sample = profile(frame)
        self.start = 0
        self.height = frame.height
        self.max_pixels = max_pixels
        self.frames = 1

    def add(self, frame):
        sample = profile(frame)
        if similar(self.sample, sample):
            return 0
        join = align(self.sample, sample)
        if (self.height + join.advance) * frame.width > self.max_pixels:
            raise AlignmentError("Reached the image memory limit.")
        cut = join.advance + join.seam
        if cut <= self.start:
            raise AlignmentError("The scrolling area changed during capture.")
        self.parts.append(self.last.crop((0, self.start, frame.width, cut)))
        self.last = frame
        self.start = join.seam
        self.height += join.advance
        self.sample = sample
        self.frames += 1
        return join.advance

    def finish(self):
        image = Image.new("RGB", (self.last.width, self.height))
        y = 0
        for part in self.parts:
            image.paste(part, (0, y))
            y += part.height
        image.paste(
            self.last.crop((0, self.start, self.last.width, self.last.height)), (0, y)
        )
        return image
