"""Manage one explicit daily job in the current user's Windows session."""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from vault import snapshot


def task_action():
    if getattr(sys, "frozen", False):
        args = [sys.executable]
    else:
        exe = Path(sys.executable)
        windowed = exe.with_name("pythonw.exe")
        args = [
            str(windowed if windowed.is_file() else exe),
            str(Path(sys.argv[0]).resolve()),
        ]
    return subprocess.list2cmdline([*args, "--scheduled"])


def task(*args):
    tool = Path(os.environ["SystemRoot"]) / "System32/schtasks.exe"
    result = subprocess.run(
        [str(tool), *args],
        check=False,
        capture_output=True,
        text=True,
        errors="replace",
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=30,
    )
    if result.returncode:
        raise OSError(
            result.stderr.strip()
            or result.stdout.strip()
            or "Task Scheduler rejected the request."
        )


def load_job(directory):
    path = directory / "daily.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not re.fullmatch(r"NBS Backup [0-9a-f]{12}", data["name"]):
        raise ValueError("Unrecognized task name.")
    return data


def register(directory, source, destination, at):
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", at):
        raise ValueError("Enter a time in 24-hour HH:MM format.")
    if load_job(directory):
        raise ValueError("Remove the existing schedule first.")
    name = f"NBS Backup {uuid4().hex[:12]}"
    data = {
        "name": name,
        "source": str(source),
        "destination": str(destination),
        "at": at,
    }
    path = directory / "daily.json"
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file)
    try:
        task(
            "/Create",
            "/SC",
            "DAILY",
            "/ST",
            at,
            "/IT",
            "/RL",
            "LIMITED",
            "/TN",
            name,
            "/TR",
            task_action(),
        )
    except (OSError, subprocess.SubprocessError):
        path.unlink()
        raise


def unregister(directory):
    if job := load_job(directory):
        task("/Delete", "/TN", job["name"], "/F")
        (directory / "daily.json").unlink()


def run_job(directory):
    status = directory / "last-run.txt"
    now = datetime.now().isoformat(timespec="seconds")
    try:
        job = load_job(directory)
        if not job:
            raise ValueError("No backup is scheduled.")
        result = snapshot(job["source"], job["destination"])
    except (OSError, ValueError, KeyError) as exc:
        status.write_text(f"{now}  Failed — {exc}", encoding="utf-8")
        return 1
    status.write_text(f"{now}  Saved {result.name}", encoding="utf-8")
    return 0
