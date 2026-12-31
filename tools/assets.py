"""Compile the shared SVGs into a Windows icon and dependency-free Tk resources."""

import json
import struct
import sys
from base64 import b64encode
from pathlib import Path

from resvg_py import svg_to_bytes

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design"


def png(svg, width):
    return svg_to_bytes(svg_path=str(svg), width=width)


def windows_icon(svg):
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    pixels = b""
    for size in sizes:
        image = png(svg, size)
        offset = 6 + 16 * len(sizes) + len(pixels)
        # In a Windows ICO directory, zero stands for 256 physical pixels.
        header += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(image), offset
        )
        pixels += image
    return header + pixels


def compile_assets(folder):
    meta = json.loads((folder / "app.json").read_text(encoding="utf-8"))
    slug = "suite" if folder == ROOT else meta["slug"].removeprefix("nbs-")
    icon = DESIGN / "icons" / f"{slug}.svg"
    (folder / "nbs.ico").write_bytes(windows_icon(icon))
    if folder == ROOT:
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        with (ROOT / "catalog_icons.py").open(
            "w", encoding="utf-8", newline="\n"
        ) as out:
            out.write('"""Setup icons compiled by tools/assets.py."""\n\nICONS = {\n')
            for app in catalog["apps"]:
                key = app["slug"]
                graphic = DESIGN / "icons" / (key.removeprefix("nbs-") + ".svg")
                out.write(f'    "{key}": "{b64encode(png(graphic, 32)).decode()}",\n')
            out.write("}\n")
    palette = (DESIGN / "tokens.json").read_text(encoding="utf-8").strip()
    with (folder / "artwork.py").open("w", encoding="utf-8", newline="\n") as out:
        out.write(
            '"""Generated from the suite design folder by tools/assets.py."""\n\n'
        )
        out.write(f"TOKENS = {palette}\n\n")
        out.write(f'ICON = "{b64encode(png(icon, 48)).decode()}"\n')
        out.write("WORDMARKS = {\n")
        for size in (62, 78, 93, 109, 124, 155, 186, 248):
            data = b64encode(png(DESIGN / "wordmark.svg", size)).decode()
            out.write(f'    {size}: "{data}",\n')
        out.write("}\n")


if __name__ == "__main__":
    for directory in sys.argv[1:] or ["."]:
        compile_assets(Path(directory).resolve())
