"""Only structured arguments reach the official Windows Package Manager."""

import os
import re
import subprocess
import unicodedata
from pathlib import Path

SOURCE = ["--source", "winget"]


def executable():
    path = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WindowsApps/winget.exe"
    if not path.exists():
        raise FileNotFoundError(
            "Install or update Microsoft App Installer to use WinGet."
        )
    return path


def exact(package):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,180}", package):
        raise ValueError(
            "This ID is truncated or unsupported. Use a more specific query or Windows Settings."
        )
    return ["--id", package, "--exact", *SOURCE]


def inspect(args):
    result = subprocess.run(
        [executable(), *args, "--disable-interactivity"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=90,
        check=False,
    )
    text = re.sub(r"\x1b\[[\d;]*[a-zA-Z]", "", result.stdout).strip()
    if result.returncode:
        reason = (result.stderr.strip() or text).splitlines()
        raise OSError(
            reason[-1][:220] if reason else f"WinGet error {result.returncode}"
        )
    return text


def columns(text):
    """WinGet pads by screen columns. Account for wide Unicode and translated headers."""
    lines = text.splitlines()
    for i, separator in enumerate(lines):
        if not i or not re.fullmatch(r"-{10,}", separator.strip()):
            continue
        header = lines[i - 1]
        marks = [m.start() for m in re.finditer(r"\S+", header)]
        if len(marks) < 3:
            continue
        starts = [len(wide(header[:m])) for m in marks]
        for line in lines[i + 1 :]:
            padded = wide(line)
            if len(padded) <= starts[2]:
                continue
            fields = [
                padded[a:b].replace("\0", "").strip()
                for a, b in zip(starts, [*starts[1:], None], strict=True)
            ]
            if all(fields[:3]) and not fields[1].startswith("-"):
                yield fields
        return


def wide(text):
    return "".join(
        ch + ("\0" if unicodedata.east_asian_width(ch) in "WF" else "") for ch in text
    )


def listing(mode, query):
    query = query.strip()
    if query and (not query.isprintable() or query.startswith("-") or len(query) > 100):
        raise ValueError("Use a short name or ID without leading dashes.")
    if mode == "install" and not query:
        raise ValueError("Enter a package name or ID to search.")
    args = ["search" if mode == "install" else "list", *SOURCE]
    if mode == "upgrade":
        args.append("--upgrade-available")
    if query:
        args.extend(["--query", query])
    raw = inspect(args)
    rows = list(columns(raw))
    if not rows:
        raise ValueError(
            "No matching packages, or this WinGet version uses an unfamiliar layout."
        )
    return rows


def review(package, mode):
    command = "list" if mode == "uninstall" else "show"
    return inspect([command, *exact(package)])


def apply_package(package, mode):
    if mode not in ("install", "upgrade", "uninstall"):
        raise ValueError("Unsupported WinGet operation.")
    # Let the user handle agreements and installer prompts in a visible console.
    result = subprocess.run(
        [executable(), mode, *exact(package), "--interactive"],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
        check=False,
    )
    if result.returncode:
        raise OSError(
            f"WinGet returned 0x{result.returncode & 0xFFFFFFFF:08X}. Review the package before retrying."
        )


def leftovers(name, package, roots):
    """Possible matches only. Inspect the first directory level and delete nothing."""

    def clean(value):
        return "".join(c for c in value.casefold() if c.isalnum())

    wanted = {clean(name), clean(package.split(".")[-1])}
    found = []
    for base in roots:
        try:
            for path in Path(base).iterdir():
                key = clean(path.name)
                if (
                    len(key) >= 3
                    and key in wanted
                    and path.is_dir()
                    and not path.is_symlink()
                ):
                    found.append(str(path))
        except OSError:
            found.append(f"Could not inspect {base}")
    return found
