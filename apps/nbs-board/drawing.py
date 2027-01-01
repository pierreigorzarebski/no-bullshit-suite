"""Board coordinates are independent of pan, zoom and DPI."""

import math
from html import escape

PALETTE = ("#FFDA32", "#9BDBCA", "#ADBFFF", "#FDBAB0", "#ECEDE9")
INK = "#202329"
TYPES = ("Note", "Box", "Oval", "Pen", "Link")


def validate(items):
    if not isinstance(items, list) or len(items) > 20000:
        raise ValueError("Invalid board.")
    nodes = {}
    for item in items:
        if (
            not isinstance(item, dict)
            or item.get("kind") not in TYPES
            or item.get("color") not in PALETTE
        ):
            raise ValueError("Unknown board element.")
        uid = item.get("id")
        points = item.get("p")
        if (
            type(uid) is not int
            or uid in nodes
            or not isinstance(points, list)
            or len(points) % 2
            or not (4 <= len(points) <= 20000)
        ):
            raise ValueError("Invalid board geometry.")
        if not all(type(n) in (float, int) and abs(n) < 1e8 for n in points):
            raise ValueError("Invalid coordinate.")
        if not isinstance(item.get("text"), str) or len(item["text"]) > 240:
            raise ValueError("Invalid caption.")
        if item["kind"] != "Pen" and len(points) != 4:
            raise ValueError("Invalid shape.")
        if item["kind"] == "Link":
            for k in ("a", "b"):
                if (
                    type(item.get(k)) is not int
                    or item[k] not in nodes
                    or nodes[item[k]]["kind"] not in TYPES[:3]
                ):
                    raise ValueError("Missing connection target.")
        nodes[uid] = item
    return items


def center(node):
    x, y, r, b = node["p"]
    return (x + r) / 2, (y + b) / 2


def edge(node, target):
    x, y = center(node)
    dx, dy = target[0] - x, target[1] - y
    w, h = max(1, abs(node["p"][2] - x)), max(1, abs(node["p"][3] - y))
    t = (
        math.hypot(dx / w, dy / h)
        if node["kind"] == "Oval"
        else max(abs(dx) / w, abs(dy) / h)
    )
    return x + dx / max(1, t), y + dy / max(1, t)


def points(item, nodes):
    if item["kind"] != "Link":
        return item["p"]
    a, b = nodes[item["a"]], nodes[item["b"]]
    return [*edge(a, center(b)), *edge(b, center(a))]


def bounds(items):
    pts = [v for i in items if i["kind"] != "Link" for v in i["p"]]
    return (
        (min(pts[::2]), min(pts[1::2]), max(pts[::2]), max(pts[1::2]))
        if pts
        else (0, 0, 1, 1)
    )


def svg(items):
    x, y, r, b = bounds(items)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x - 30} {y - 30} {r - x + 60} {b - y + 60}">',
        '<defs><marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#626A74"/></marker></defs>',
    ]
    nodes = {i["id"]: i for i in items}
    for item in sorted(items, key=lambda i: i["kind"] != "Link"):
        kind = item["kind"]
        line = points(item, nodes)
        color = item["color"]
        if kind in ("Pen", "Link"):
            options = (
                'stroke="#626A74" marker-end="url(#arrow)"'
                if kind == "Link"
                else f'stroke="{color}"'
            )
            out.append(
                f'<polyline points="{" ".join(map(str, line))}" fill="none" stroke-width="3" {options}/>'
            )
            continue
        l, t, r, b = line
        cx, cy = center(item)
        if kind == "Oval":
            out.append(
                f'<ellipse cx="{cx}" cy="{cy}" rx="{abs(r - l) / 2}" ry="{abs(b - t) / 2}" fill="{color}"/>'
            )
        else:
            out.append(
                f'<rect x="{min(l, r)}" y="{min(t, b)}" width="{abs(r - l)}" height="{abs(b - t)}" fill="{color}"/>'
            )
        out.append(
            f'<text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="central" fill="{INK}" font-family="sans-serif" font-size="15">{escape(item["text"])}</text>'
        )
    return "\n".join([*out, "</svg>"])
