"""Keep rectangles inside a currently connected display's usable area."""

import math


def tile(area, n, style):
    if n < 1:
        return []
    x, y, width, height = area
    columns = (
        n if style == "Columns" else 1 if style == "Rows" else math.ceil(math.sqrt(n))
    )
    rows = math.ceil(n / columns)
    if width // columns < 180 or height // rows < 120:
        raise ValueError(
            "Too many windows for this layout. Try Grid or a smaller selection."
        )
    result = []
    for i in range(n):
        row, col = divmod(i, columns)
        count = min(columns, n - row * columns)
        left = width * col // count
        top = height * row // rows
        result.append(
            (
                x + left,
                y + top,
                width * (col + 1) // count - left,
                height * (row + 1) // rows - top,
            )
        )
    return result


def fit(rect, screens):
    x, y, w, h = rect

    def overlap(area):
        a, b, c, d = area
        return max(0, min(a + c, x + w) - max(x, a)) * max(
            0, min(y + h, b + d) - max(y, b)
        )

    a, b, c, d = max(screens, key=overlap)
    w, h = min(c, max(100, w)), min(d, max(80, h))
    return max(a, min(x, a + c - w)), max(b, min(y, b + d - h)), w, h


def match(layout, items, screens):
    """Use only unambiguous exact titles. Reopened duplicate titles are skipped."""
    pairs = []
    for name, title, rect, zoom in layout:
        found = [
            w for w in items if w.name == name and w.title == title and not w.iconic
        ]
        if len(found) == 1 and not any(w == found[0] for w, _, _ in pairs):
            pairs.append((found[0], fit(rect, screens), zoom))
    return pairs
