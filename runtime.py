"""Optional Python libraries for the tray. The Windows builds bundle their own."""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from tkinter import messagebox

WHEELS = Path(__file__).with_name("wheels.json")


def requirements(slug, source=WHEELS):
    lock = json.loads(source.read_text(encoding="utf-8"))
    lines = []
    for name in lock["apps"].get(slug, []):
        package = lock["packages"][name]
        version = package["version"]
        hashes = package["sha256"]
        if (
            not re.fullmatch(r"[a-zA-Z0-9_-]+", name)
            or not re.fullmatch(r"\d+(?:\.\d+)+", version)
            or not hashes
            or not all(re.fullmatch(r"[a-f0-9]{64}", value) for value in hashes)
        ):
            raise ValueError(f"Invalid wheel lock for {slug}")
        lines.append(
            f"{name}=={version}"
            + "".join(f" --hash=sha256:{value}" for value in hashes)
        )
    return lines


def interpreter(exe):
    console = exe.with_name("python.exe")
    return console if console.is_file() else exe


def command(exe, *args):
    return subprocess.run(
        [str(exe), "-I", *map(str, args)],
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        capture_output=True,
        text=True,
        errors="replace",
        timeout=240,
    )


def compatible(exe, pins):
    if not exe.is_file():
        return False
    # Ask the same isolated interpreter that will run the zipapp. The user's
    # site-packages directory is deliberately not on its import path.
    probe = """import sys
from importlib.metadata import version,PackageNotFoundError
try:
    sys.exit(0 if all(version(k)==v for k,v in (s.split('==') for s in sys.argv[1:])) else 1)
except PackageNotFoundError:
    sys.exit(1)"""
    return command(exe, "-c", probe, *pins).returncode == 0


def install(exe, directory, lines):
    directory.mkdir(parents=True, exist_ok=True)
    env = directory / "env"
    target = env / "Scripts" / "python.exe"
    result = command(exe, "-m", "venv", env)
    if result.returncode:
        raise OSError(
            "Creating the private Python environment failed.\n" + result.stderr[-500:]
        )
    with tempfile.TemporaryDirectory(dir=directory) as temp:
        requirements_file = Path(temp) / "locked.txt"
        requirements_file.write_text("\n".join(lines) + "\n", encoding="ascii")
        result = command(
            target,
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "--no-input",
            "install",
            "--only-binary=:all:",
            "--require-hashes",
            "--no-deps",
            "--index-url",
            "https://pypi.org/simple",
            "-r",
            requirements_file,
        )
    if result.returncode:
        raise OSError(
            "Package setup failed. Use 64-bit Windows Python 3.11+ with pip.\n"
            + result.stderr[-700:]
        )
    return target


def choose(app, base):
    exe = interpreter(Path(sys.executable))
    lines = requirements(app.slug)
    pins = [line.split()[0] for line in lines]
    if not pins or compatible(exe, pins):
        return exe
    # A lock change gets a new directory. No global pip installs or upgrades.
    key = hashlib.sha256("\n".join(lines).encode("ascii")).hexdigest()[:16]
    directory = base / "runtimes" / sys.implementation.cache_tag / key
    target = directory / "env" / "Scripts" / "python.exe"
    if compatible(target, pins):
        return target
    if not messagebox.askokcancel(
        f"NBS {app.name} needs Python packages",
        "Download these packages from PyPI into a private NBS environment?\n\n"
        + "\n".join(pins)
        + "\n\nThe installer checks the wheel hashes in wheels.json. This can take a minute.",
    ):
        return None
    target = install(exe, directory, lines)
    if not compatible(target, pins):
        raise OSError("The private environment did not pass its version check.")
    return target
