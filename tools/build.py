"""Build independent Windows apps and their inspectable Python zipapps.

Run from the suite root, e.g. python tools/build.py apps/nbs-learn .
Pass the suite last so its installer contains the updated catalog.
"""

import argparse
import ast
import hashlib
import importlib.util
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
        report = Path(temp) / "check.txt"
        env = dict(
            os.environ, LOCALAPPDATA=temp, APPDATA=temp, NBS_CHECK_REPORT=str(report)
        )
        try:
            run(*cmd, "--smoke-test", cwd=temp, env=env, timeout=40)
        except subprocess.CalledProcessError:
            if report.is_file():
                print(report.read_text(encoding="utf-8"), file=sys.stderr)
            raise


def bundle_features():
    """PyInstaller cannot discover imports inside data archives on its own."""
    options = []
    packages = {
        "PIL",
        "pypdf",
        "pypdfium2",
        "pyaudiowpatch",
        "zxingcpp",
        "cryptography",
        "psutil",
        "ctranslate2",
        "sentencepiece",
        "numpy",
        "yaml",
    }
    modules = set()
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    for item in catalog["apps"]:
        slug = item["slug"]
        path = OUT / slug / (slug + ".pyz")
        if digest(path) != item["pyz"]:
            raise ValueError(f"Unverified archive for {slug}")
        options.extend(["--add-data", f"{path}:features"])
        with zipfile.ZipFile(path) as source:
            for name in source.namelist():
                if not name.endswith(".py"):
                    continue
                for node in ast.walk(ast.parse(source.read(name))):
                    if isinstance(node, ast.Import):
                        modules.update(alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        modules.add(node.module)
                        # These packages expose submodules via "from ... import ...".
                        if node.module in {
                            "tkinter",
                            "PIL",
                            "cryptography",
                            "cryptography.hazmat.primitives",
                            "cryptography.hazmat.primitives.asymmetric",
                        }:
                            modules.update(
                                f"{node.module}.{a.name}" for a in node.names
                            )
    for module in sorted(modules):
        if module.split(".")[0] in sys.stdlib_module_names | packages:
            options.extend(["--hidden-import", module])
    return options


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
            *bundle_features(),
        ]
        if suite
        else []
    )
    requirements = repo / "requirements.txt"
    if requirements.exists():
        specs = (
            list((ROOT / "apps").glob("*/requirements.txt"))
            if suite
            else [requirements]
        )
        for line in sorted(
            {s for file in specs for s in file.read_text(encoding="utf-8").splitlines()}
        ):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            package = line.split("==")[0].strip()
            if package:
                extra.extend(["--copy-metadata", package])
            if package == "zxing-cpp":
                # NumPy and ZXing can ship an identically named C++ runtime.
                # Preserve the second wheel's own DLL directory in the combined EXE.
                spec = importlib.util.find_spec("zxingcpp")
                libs = Path(spec.origin).parents[1] / "zxing_cpp.libs"
                for binary in libs.glob("*.dll"):
                    extra.extend(["--add-binary", f"{binary}:zxing_cpp.libs"])
            if package == "ctranslate2":
                extra.extend(["--collect-binaries", package])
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
