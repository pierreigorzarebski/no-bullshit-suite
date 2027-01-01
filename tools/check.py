"""Run each project's tests and smoke test in its own Python interpreter."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    folders = [ROOT, *(ROOT / "apps" / item["slug"] for item in data["apps"])]
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp)
        for folder in folders:
            print(f"Checking {folder.name}", flush=True)
            for args in (
                ["-m", "unittest", "discover", "-v"],
                ["main.py", "--smoke-test"],
            ):
                subprocess.run(
                    [sys.executable, *args],
                    cwd=folder,
                    env=env,
                    check=True,
                    timeout=180,
                )
        for script in ("check_lan.py", "check_panels.py"):
            subprocess.run(
                [sys.executable, ROOT / "tools" / script],
                cwd=ROOT,
                env=env,
                check=True,
                timeout=100,
            )


if __name__ == "__main__":
    main()
