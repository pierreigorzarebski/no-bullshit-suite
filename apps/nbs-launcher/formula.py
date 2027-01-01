"""A small numeric grammar. No eval, calls, identifiers or attribute access."""

import ast
import math
import operator
import re

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
GROUPS = [
    {
        "mm": 0.001,
        "cm": 0.01,
        "m": 1,
        "km": 1000,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
    },
    {"mg": 0.001, "g": 1, "kg": 1000, "lb": 453.59237, "oz": 28.349523125},
    {"ms": 0.001, "s": 1, "min": 60, "h": 3600, "day": 86400},
    {
        "b": 1,
        "kb": 1000,
        "mb": 10**6,
        "gb": 10**9,
        "tb": 10**12,
        "kib": 1024,
        "mib": 2**20,
        "gib": 2**30,
        "tib": 2**40,
    },
    {"ml": 1, "l": 1000, "gal": 3785.411784},
]


def number(node):
    if isinstance(node, ast.Constant) and type(node.value) in (float, int):
        value = float(node.value)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = number(node.operand) * (-1 if isinstance(node.op, ast.USub) else 1)
    elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = number(node.left), number(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent too large")
        value = OPS[type(node.op)](left, right)
    else:
        raise ValueError("Use numbers and arithmetic only.")
    if isinstance(value, complex) or not math.isfinite(value):
        raise ValueError("Result is outside the supported range.")
    return value


def convert(value, src, dst):
    if src in ("c", "f", "k") and dst in ("c", "f", "k"):
        c = {"c": value, "f": (value - 32) / 1.8, "k": value - 273.15}[src]
        return {"c": c, "f": c * 1.8 + 32, "k": c + 273.15}[dst]
    for group in GROUPS:
        if src in group and dst in group:
            return value * group[src] / group[dst]
    raise ValueError("Use compatible units.")


def result(text):
    text = text.strip().removeprefix("=").strip()
    if not text or len(text) > 150 or text[0] not in "0123456789-+.(":
        return None
    match = re.fullmatch(
        r"(.+?)\s*([a-z]+)\s+(?:to|in)\s+([a-z]+)", text, re.IGNORECASE
    )
    expression = match[1].strip() if match else text
    try:
        value = number(ast.parse(expression.replace("^", "**"), mode="eval").body)
        if match:
            value = convert(value, match[2].lower(), match[3].lower())
        if math.isfinite(value):
            return f"{value:.12g}" + (" " + match[3] if match else "")
    except (ValueError, SyntaxError, ArithmeticError, RecursionError):
        return None
    return None
