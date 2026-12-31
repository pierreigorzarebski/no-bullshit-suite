"""Build the collection, refresh Explorer's pins, then stage one GitHub release."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build import OUT, ROOT, archive, build, digest


def read_catalog():
    return json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))


def assemble():
    folders = [ROOT / "apps" / app["slug"] for app in read_catalog()["apps"]]
    explorer = ROOT / "apps" / "nbs-explorer"
    for folder in folders:
        if folder != explorer:
            build(folder)
    subprocess.run([sys.executable, ROOT / "tools" / "companions.py"], check=True)
    build(explorer)
    build(ROOT)


def stage():
    """Reject stale sources or binaries before assembling the release assets."""
    data = read_catalog()
    destination = OUT / ("v" + data["release"])
    assets = [OUT / "no-bullshit-suite" / "NBS-Setup.exe"]
    with tempfile.TemporaryDirectory() as temp:
        for app in data["apps"]:
            slug = app["slug"]
            source = Path(temp) / (slug + ".pyz")
            archive(ROOT / "apps" / slug, source)
            if digest(source) != app["pyz"]:
                raise ValueError(f"{slug} has changed since its last build")
            for kind in ("exe", "pyz"):
                artifact = OUT / slug / (slug + "." + kind)
                if digest(artifact) != app[kind]:
                    raise ValueError(f"Hash mismatch for {artifact.name}")
                assets.append(artifact)
    destination.mkdir(exist_ok=True)
    lines = []
    for artifact in assets:
        path = destination / artifact.name
        shutil.copyfile(artifact, path)
        lines.append(f"{digest(path)}  {path.name}\n")
    (destination / "SHA256SUMS").write_text(
        "".join(lines), encoding="ascii", newline="\n"
    )
    print(f"Staged {len(assets)} assets and SHA256SUMS in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--stage-only",
        action="store_true",
        help="Use existing local builds after rebuilding Setup",
    )
    if parser.parse_args().stage_only:
        build(ROOT)
    else:
        assemble()
    stage()
