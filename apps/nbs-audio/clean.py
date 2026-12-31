"""Two-pass loudness correction and silence detection at the outer edges only."""

import json
import math
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Options:
    trim: bool
    denoise: bool
    normalize: bool
    target: int

    def __post_init__(self):
        if not -30 <= self.target <= -10:
            raise ValueError("Choose a loudness between −30 and −10 LUFS.")


def edges(report, duration):
    start, end = 0, duration
    pending = None
    for name, value in re.findall(r"silence_(start|end):\s*([\d.e+-]+)", report):
        t = float(value)
        if name == "start":
            pending = t
        elif pending is not None:
            if pending < 0.01:
                start = max(0, t - 0.05)
            if t >= duration - 0.06:
                end = min(duration, pending + 0.05)
            pending = None
    if end - start < 0.05:
        raise ValueError("The track appears silent. Disable silence trimming.")
    return start, end


def measured(log, target):
    block = re.search(r'\{\s*"input_i"[^}]+\}', log)
    if not block:
        raise ValueError("Could not measure loudness.")
    data = json.loads(block.group())
    names = {
        "measured_I": "input_i",
        "measured_LRA": "input_lra",
        "measured_TP": "input_tp",
        "measured_thresh": "input_thresh",
        "offset": "target_offset",
    }
    values = {name: float(data[key]) for name, key in names.items()}
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("Too quiet or short to normalize. Disable normalization.")
    return f"loudnorm=I={target}:TP=-1.5:LRA=11:linear=true" + "".join(
        f":{k}={v}" for k, v in values.items()
    )


def clean(job, media, options, output):
    if not media.audio:
        raise ValueError("Select an audio track or video with sound.")
    source = [*job.source(media.path), "-map", "0:a:0", "-vn"]

    def analyse(filters):
        return job.run([*source, "-af", ",".join(filters), "-f", "null", "-"])[1]

    filters = []
    if options.trim:
        job.report("Finding leading and trailing silence…")
        start, end = edges(analyse(["silencedetect=noise=-45dB:d=0.25"]), media.seconds)
        filters.extend([f"atrim=start={start}:end={end}", "asetpts=PTS-STARTPTS"])
    if options.denoise:
        filters.append("afftdn=nr=12:nf=-40:tn=1")
    if options.normalize:
        job.report("Measuring loudness…")
        log = analyse(
            [*filters, f"loudnorm=I={options.target}:TP=-1.5:LRA=11:print_format=json"]
        )
        filters.append(measured(log, options.target))
    job.report("Writing cleaned audio…")
    codec = {
        ".wav": ["pcm_s16le"],
        ".flac": ["flac"],
        ".mp3": ["libmp3lame", "-b:a", "192k"],
    }[output.suffix]
    job.run(
        [
            *source,
            "-af",
            ",".join(filters) or "anull",
            "-ar",
            "48000",
            "-c:a",
            *codec,
            "-map_metadata",
            "-1",
            output,
        ]
    )
