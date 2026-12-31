"""Fit under a measured byte ceiling. Never publish an estimate."""

import os
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

UNITS = {"MB": 1_000_000, "MiB": 1_048_576, "KB": 1000, "bytes": 1}


def ceiling(text, unit):
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Enter a numeric size limit.") from exc
    if not value.is_finite() or not Decimal("0.000001") <= value <= 10**12:
        raise ValueError("Enter a positive size limit.")
    n, d = value.as_integer_ratio()
    limit = n * UNITS[unit] // d
    if not 1024 <= limit <= 10**12:
        raise ValueError("Choose a limit between 1,024 bytes and 1 TB.")
    return limit


def rates(media, limit):
    # Reserve room for container headers and AAC variation. Measure after each pass.
    total = int((limit - 1024) * 7.6 / media.seconds)
    if media.kind == "audio":
        if total < 16000:
            raise ValueError("Allow at least 16 kb/s for this audio.")
        return 0, min(256000, total)
    audio = min(128000, max(24000, total // 5)) if media.audio else 0
    if total - audio < 40000:
        raise ValueError("This video needs a larger budget. Trim it in Cut first.")
    return min(total - audio, 30_000_000), audio


def fit(job, media, limit, folder):
    ext = {"video": ".mp4", "audio": ".m4a", "image": ".jpg"}[media.kind]
    output = Path(folder) / ("preview" + ext)
    output.unlink(missing_ok=True)
    source = job.source(media.path)
    if media.kind == "image":
        for edge in (
            max(media.width, media.height),
            2048,
            1440,
            1024,
            720,
            480,
            320,
            160,
        ):
            if edge > max(media.width, media.height):
                continue
            for quality in (2, 5, 10, 16, 24, 31):
                job.report(f"Testing JPEG · {edge} px · quality step {quality}")
                job.run(
                    [
                        *source,
                        "-map",
                        "0:V:0",
                        "-vf",
                        f"scale={edge}:{edge}:force_original_aspect_ratio=decrease",
                        "-frames:v",
                        "1",
                        "-q:v",
                        str(quality),
                        "-map_metadata",
                        "-1",
                        output,
                    ]
                )
                if 0 < output.stat().st_size <= limit:
                    return output
    else:
        video, audio = rates(media, limit)
        # Keep pass logs out of the user's folder, including on cancellation.
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            for attempt in range(4):
                common = []
                sound = (
                    ["-map", "0:a:0", "-c:a", "aac", "-ac", "2", "-b:a", str(audio)]
                    if audio
                    else ["-an"]
                )
                if video:
                    edge = min(
                        max(media.width, media.height),
                        1920
                        if video >= 2_000_000
                        else 1280
                        if video >= 650_000
                        else 720,
                    )
                    common = [
                        "-map",
                        "0:V:0",
                        "-vf",
                        f"scale={edge}:{edge}:force_original_aspect_ratio=decrease:force_divisible_by=2,format=yuv420p",
                        "-c:v",
                        "libx264",
                        "-preset",
                        "fast",
                        "-b:v",
                        str(video),
                        "-passlogfile",
                        str(Path(temp) / "stats"),
                    ]
                    job.report(f"Pass 1 of 2 · analysing {media.path.name}")
                    job.run(
                        [
                            *source,
                            *common,
                            "-pass",
                            "1",
                            "-an",
                            "-f",
                            "null",
                            os.devnull,
                        ]
                    )
                    common += ["-pass", "2"]
                job.report(
                    f"Encoding · {(video + audio) // 1000:,} kb/s · attempt {attempt + 1}"
                )
                job.run(
                    [
                        *source,
                        *common,
                        *sound,
                        "-movflags",
                        "+faststart",
                        "-map_metadata",
                        "-1",
                        output,
                    ]
                )
                actual = output.stat().st_size
                if 0 < actual <= limit:
                    return output
                factor = 0.91 * limit / max(actual, 1)
                video, audio = int(video * factor), int(audio * factor)
    output.unlink(missing_ok=True)
    raise ValueError(
        "No version fit the budget. Increase the limit or shorten the file."
    )
