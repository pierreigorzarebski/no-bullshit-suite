"""Launch only pinned suite companions of the same distribution type."""

import hashlib
import subprocess
import sys
from pathlib import Path

from versions import COMPANIONS


def command(base, slug, args, frozen):
    release = COMPANIONS[slug]
    mode = "exe" if frozen else "pyz"
    name = slug + "." + mode
    if frozen:
        asset = base / "apps" / slug / name
        prefix = []
    else:
        asset = base / "source" / slug / release["version"] / name
        python = Path(sys.executable)
        windowed = python.with_name("pythonw.exe")
        prefix = [str(windowed if windowed.is_file() else python), "-I"]
    if not asset.is_file() or asset.is_symlink():
        raise FileNotFoundError(
            f"Install {slug} {release['version']} with the same suite distribution first."
        )
    with asset.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != release[mode]:
            raise ValueError(
                f"{name} does not match this Explorer release. Update both apps together."
            )
    result = [*prefix, str(asset), *map(str, args)]
    if len(subprocess.list2cmdline(result).encode("utf-16-le")) > 65000:
        raise ValueError("This selection is too long for Windows. Choose fewer files.")
    return result


def launch(base, slug, args):
    cmd = command(base, slug, args, getattr(sys, "frozen", False))
    return subprocess.Popen(cmd, cwd=base)
