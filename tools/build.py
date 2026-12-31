"""Build independent Windows apps and their inspectable Python zipapps.

Run from the suite root, e.g. python tools/build.py apps/nbs-learn .
Pass the suite last so its installer contains the updated catalog.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"


def run(*args, cwd=ROOT, **kwargs):
    subprocess.run(args, cwd=cwd, check=True, **kwargs)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(repo, path):
    """Include top-level Python modules and license files only."""
    files = sorted(repo.glob("*.py")) + [repo / "LICENSE", repo / "NOTICE"]
    with zipfile.ZipFile(path, "w") as out:
        for file in files:
            if file.name.startswith("test_"):
                continue
            name = "__main__.py" if file.name == "main.py" else file.name
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            out.writestr(
                info, file.read_bytes().replace(b"\r\n", b"\n"), zipfile.ZIP_DEFLATED
            )


def smoke(*cmd):
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp)
        run(*cmd, "--smoke-test", cwd=temp, env=env, timeout=40)


def build(repo):
    suite = repo == ROOT
    app = json.loads((repo / "app.json").read_text(encoding="utf-8"))
    slug = app["slug"]
    run(sys.executable, "-m", "unittest", "discover", "-v", cwd=repo)
    dest = OUT / slug
    dest.mkdir(parents=True, exist_ok=True)
    name = "NBS-Setup" if suite else slug
    exe = dest / (name + ".exe")
    extra = (
        [
            "--add-data",
            f"{repo / 'catalog.json'}:.",
            "--add-data",
            f"{repo / 'nbs.ico'}:.",
        ]
        if suite
        else []
    )
    requirements = repo / "requirements.txt"
    # The root requirements file is a development list. Only standalone
    # applications bundle third-party distributions in their Windows EXEs.
    if not suite and requirements.exists():
        for line in requirements.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            package = line.split("==")[0].strip()
            if package:
                extra.extend(["--copy-metadata", package])
            if package == "pypdfium2":
                extra.extend(
                    ["--collect-all", "pypdfium2_raw", "--collect-all", package]
                )
    run(
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--noupx",
        "--log-level",
        "WARN",
        "--name",
        name,
        "--icon",
        repo / "nbs.ico",
        "--distpath",
        dest,
        "--workpath",
        ROOT / "build" / slug,
        "--specpath",
        dest,
        *extra,
        "main.py",
        cwd=repo,
    )
    smoke(exe)
    assets = [exe]
    if not suite:
        source = dest / (slug + ".pyz")
        archive(repo, source)
        smoke(sys.executable, source)
        assets.append(source)
        app.update(exe=digest(exe), pyz=digest(source))
        file = ROOT / "catalog.json"
        catalog = json.loads(file.read_text(encoding="utf-8"))
        entries = {item["slug"]: item for item in catalog["apps"]}
        entries[slug] = app
        catalog["apps"] = sorted(entries.values(), key=lambda item: item["name"])
        file.write_text(
            json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    (dest / "SHA256SUMS").write_text(
        "".join(f"{digest(p)}  {p.name}\n" for p in assets),
        encoding="ascii",
        newline="\n",
    )
    print(f"Built and smoke-tested {slug} {app['version']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projects", type=Path, nargs="+")
    for project in parser.parse_args().projects:
        build(project.resolve())
