"""Pure, Unicode-aware transformations. Line tools preserve a final newline."""

import json
import re
import textwrap
from difflib import unified_diff


def lines(text, transform):
    if not text:
        return ""
    output = list(transform(text.splitlines()))
    ending = "\n" if output and text.endswith(("\n", "\r")) else ""
    return "\n".join(output) + ending


def reject_constant(token):
    raise ValueError(f"{token} is not valid JSON")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def pretty(text):
    data = json.loads(
        text, object_pairs_hook=unique_keys, parse_constant=reject_constant
    )
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)


OPERATIONS = {
    "Remove duplicate lines": lambda s: lines(s, dict.fromkeys),
    "Trim line edges": lambda s: lines(s, lambda rows: map(str.strip, rows)),
    "Remove blank lines": lambda s: lines(
        s, lambda rows: (r for r in rows if r.strip())
    ),
    "Sort lines A–Z": lambda s: lines(s, lambda rows: sorted(rows, key=str.casefold)),
    "Sort lines Z–A": lambda s: lines(
        s, lambda rows: sorted(rows, key=str.casefold, reverse=True)
    ),
    "Reverse lines": lambda s: lines(s, reversed),
    "Collapse spaces": lambda s: re.sub(r"[ \t]+", " ", s),
    "Remove indentation": textwrap.dedent,
    "Join into one line": lambda s: " ".join(s.split()),
    "UPPERCASE": str.upper,
    "lowercase": str.lower,
    "Format JSON": pretty,
}


def differences(left, right):
    """Make missing trailing newlines visible in a readable unified diff."""
    chunks = unified_diff(
        left.splitlines(keepends=True),
        right.splitlines(keepends=True),
        fromfile="Input",
        tofile="Result",
    )
    return "".join(
        line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
        for line in chunks
    )
