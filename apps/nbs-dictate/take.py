"""Each take is temporary. Keep only the recognized words."""

import tempfile
from pathlib import Path

from recorder import record
from speech import recognize


def capture(job, recognizer, language, stop, update):
    with tempfile.TemporaryDirectory(prefix="nbs-take-") as temp:
        job.check()
        wave = record(Path(temp), stop, update)
        job.check()
        cues = recognize(job, recognizer, wave, language)
        return " ".join(cue.text for cue in cues)


def insertion(text, before, after):
    """Leave existing spaces, line breaks and punctuation around the selection."""
    leading = " " if before and not before.isspace() and before not in "([{" else ""
    trailing = " " if after and not after.isspace() and after not in ".,!?:;)]}" else ""
    return leading + text.strip() + trailing
